import json
import os
import subprocess
import sys
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.infrastructure.llm import configuration as config
from app.infrastructure.llm.adapter import chat, llm_status
from app.main import app
from tests.conftest import ok, register_and_login

FAKE_KEY = "test-only-secret-never-real"


@pytest.fixture(autouse=True)
def isolated_model_settings(monkeypatch, tmp_path):
    monkeypatch.setattr(settings,"storage_root",str(tmp_path/"storage"))
    monkeypatch.setattr(settings,"llm_api_key","")
    monkeypatch.setattr(settings,"llm_base_url","")
    monkeypatch.setattr(settings,"llm_model","")


@pytest.fixture()
def local_client():
    with TestClient(app,client=("127.0.0.1",45678),base_url="http://127.0.0.1") as client:
        register_and_login(client,"settings_tester")
        yield client


def body(**changes):
    result={"provider":"openai_compatible","enabled":True,"base_url":"https://models.example.test/v1/","model":"research-model","api_key":FAKE_KEY}
    result.update(changes)
    return result


def test_save_redacts_key_and_updates_all_status_readers(local_client):
    saved=ok(local_client.put("/api/v1/settings/llm",json=body()))
    assert saved["configured"] and saved["has_api_key"]
    assert "api_key" not in saved and FAKE_KEY not in json.dumps(saved)
    assert saved["base_url"] == "https://models.example.test/v1"
    assert settings.llm_configured
    assert llm_status()["model"] == "research-model"
    assert ok(local_client.get("/api/v1/figures/catalog"))["llm_configured"]
    assert local_client.get("/health").json()["llm_configured"]
    assert FAKE_KEY not in local_client.get("/api/v1/agents/status").text
    assert json.loads(config.config_path().read_text())["api_key"] == FAKE_KEY


def test_blank_preserves_key_disable_then_clear_and_missing_fields(local_client):
    ok(local_client.put("/api/v1/settings/llm",json=body()))
    ok(local_client.put("/api/v1/settings/llm",json=body(api_key="",model="other-model")))
    assert config.effective_config()[0].api_key.get_secret_value() == FAKE_KEY
    assert local_client.put("/api/v1/settings/llm",json=body(api_key="",clear_api_key=True)).status_code == 422
    cleared=ok(local_client.put("/api/v1/settings/llm",json=body(api_key="",enabled=False,clear_api_key=True)))
    assert not cleared["configured"] and not cleared["has_api_key"]
    assert local_client.put("/api/v1/settings/llm",json=body(api_key="")).status_code == 422
    assert not list(config.config_path().parent.glob("*.tmp"))


def test_changed_destination_needs_new_key(local_client):
    ok(local_client.put("/api/v1/settings/llm",json=body()))
    response=local_client.post("/api/v1/settings/llm/test",json=body(api_key="",base_url="https://other.example.test/v1"))
    assert response.status_code == 422
    assert "重新输入" in response.json()["message"]
    assert config.effective_config()[0].base_url == "https://models.example.test/v1"


def test_connection_uses_candidate_and_never_persists_it(local_client,monkeypatch):
    seen=[]
    def post(url,**kwargs):
        seen.append((url,kwargs))
        return httpx.Response(200,json={"choices":[{"message":{"content":"OK"}}]},request=httpx.Request("POST",url))
    monkeypatch.setattr(config.httpx,"post",post)
    response=ok(local_client.post("/api/v1/settings/llm/test",json=body()))
    assert response["ok"] and not config.config_path().exists()
    assert seen[0][0] == "https://models.example.test/v1/chat/completions"
    assert seen[0][1]["headers"]["Authorization"] == "Bearer " + FAKE_KEY
    assert not seen[0][1]["follow_redirects"]
    assert not seen[0][1]["trust_env"]
    ok(local_client.put("/api/v1/settings/llm",json=body()))
    assert chat([{"role":"user","content":"Hello"}]) == "OK"


@pytest.mark.parametrize("status",[401,403,404,429,500])
def test_errors_do_not_echo_provider_body_or_credentials(local_client,monkeypatch,status):
    def post(url,**kwargs):
        return httpx.Response(status,text="provider reflected key: "+FAKE_KEY,request=httpx.Request("POST",url))
    monkeypatch.setattr(config.httpx,"post",post)
    response=local_client.post("/api/v1/settings/llm/test",json=body())
    assert response.status_code == 502 and FAKE_KEY not in response.text
    assert str(status) in response.json()["message"]


def test_timeout_and_invalid_response(local_client,monkeypatch):
    def timeout(*args,**kwargs): raise httpx.ReadTimeout(FAKE_KEY)
    monkeypatch.setattr(config.httpx,"post",timeout)
    response=local_client.post("/api/v1/settings/llm/test",json=body())
    assert response.status_code == 504 and FAKE_KEY not in response.text
    monkeypatch.setattr(config.httpx,"post",lambda url,**kw:httpx.Response(200,json={"secret":FAKE_KEY},request=httpx.Request("POST",url)))
    response=local_client.post("/api/v1/settings/llm/test",json=body())
    assert response.status_code == 502 and FAKE_KEY not in response.text


@pytest.mark.parametrize("url",["file:///etc/passwd","https://user:password@example.test/v1","https://example.test/v1?key=secret","https://example.test/v1#secret","https://example.test/v1/chat/completions"])
def test_invalid_url_is_rejected(local_client,url):
    response=local_client.put("/api/v1/settings/llm",json=body(base_url=url))
    assert response.status_code == 422
    assert not config.config_path().exists()


def test_access_requires_auth_local_address_and_valid_origin():
    with TestClient(app,client=("127.0.0.1",123),base_url="http://127.0.0.1") as client:
        assert client.get("/api/v1/settings/llm").status_code == 401
        register_and_login(client,"settings_auth")
        assert client.put("/api/v1/settings/llm",json=body(),headers={"Origin":"https://attacker.example"}).status_code == 403
        assert client.get("/api/v1/settings/llm").status_code == 200
    with TestClient(app,client=("192.0.2.1",123)) as client:
        register_and_login(client,"settings_remote")
        assert client.get("/api/v1/settings/llm").status_code == 403


def test_worker_process_reads_saved_configuration(local_client):
    ok(local_client.put("/api/v1/settings/llm",json=body()))
    result=subprocess.run([sys.executable,"-c","from app.infrastructure.llm.configuration import effective_config; c,s=effective_config(); print(c.configured, c.model, s)"],
                          cwd=str(Path(__file__).resolve().parents[1]),
                          env={**os.environ,"STORAGE_ROOT":str(settings.storage_path),"PYTHONDONTWRITEBYTECODE":"1"},capture_output=True,text=True,timeout=20)
    assert result.returncode == 0, result.stderr
    assert "True research-model local" in result.stdout
    assert FAKE_KEY not in result.stdout


def test_corrupt_file_disables_instead_of_reusing_environment_secret(monkeypatch):
    path=config.config_path();path.parent.mkdir(parents=True);path.write_text("bad-json")
    monkeypatch.setattr(settings,"llm_api_key","old-key")
    monkeypatch.setattr(settings,"llm_base_url","https://models.example.test/v1")
    monkeypatch.setattr(settings,"llm_model","old-model")
    assert not settings.llm_configured
    assert config.public_config()["source"] == "unreadable"
