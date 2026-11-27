"""Production routing and startup guards, independent of Render billing."""
import importlib.util
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.hosting import StudioStaticFiles


@pytest.fixture()
def hosted(tmp_path):
    (tmp_path / "index.html").write_text("<html>Wenxu studio</html>", encoding="utf-8")
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "app.js").write_text("console.log('studio')", encoding="utf-8")
    application = FastAPI()

    @application.get("/api/v1/ping")
    def ping():
        return {"ok": True}

    application.mount("/", StudioStaticFiles(directory=tmp_path, html=True))
    with TestClient(application) as client:
        yield client


@pytest.mark.parametrize("path", ["/", "/login", "/register", "/dashboard", "/charts/example", "/diagrams/example"])
def test_frontend_routes_can_be_opened_directly(hosted, path):
    response = hosted.get(path)
    assert response.status_code == 200
    assert "Wenxu studio" in response.text
    assert response.headers["cache-control"] == "no-cache"


@pytest.mark.parametrize("path", ["/api/v1/missing", "/api", "/assets/missing.js", "/vendor/missing", "/.env", "/health", "/ready"])
def test_missing_api_and_assets_do_not_become_spa_html(hosted, path):
    assert hosted.get(path).status_code == 404


def test_real_api_and_javascript_are_preserved(hosted):
    assert hosted.get("/api/v1/ping").json() == {"ok": True}
    response = hosted.get("/assets/app.js")
    assert response.status_code == 200
    assert "console.log" in response.text
    assert "javascript" in response.headers["content-type"]
    assert hosted.post("/dashboard").status_code == 405


@pytest.fixture()
def bootstrap(monkeypatch, tmp_path):
    path = Path(__file__).resolve().parents[2] / "scripts" / "start_render.py"
    spec = importlib.util.spec_from_file_location("start_render_under_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for key in ("DATABASE_URL", "STORAGE_ROOT", "CORS_ORIGINS", "APP_ENV", "DEMO_MODE", "SECRET_KEY", "PORT"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("WENXU_DATA_DIR", str(tmp_path / "persistent"))
    monkeypatch.setenv("SECRET_KEY", "isolated-startup-verification-key-long-enough")
    monkeypatch.setenv("RENDER_EXTERNAL_URL", "https://wenxu.example.test")
    return module


def test_bootstrap_uses_mounted_directory_and_public_origin(bootstrap):
    import os

    assert bootstrap.prepare_environment() == 10000
    assert os.environ["DATABASE_URL"].endswith("/persistent/wenxu.db")
    assert Path(os.environ["STORAGE_ROOT"]).is_dir()
    assert os.environ["CORS_ORIGINS"] == "https://wenxu.example.test"
    assert os.environ["APP_ENV"] == "production"


@pytest.mark.parametrize("key,value", [("SECRET_KEY", "weak"), ("APP_ENV", "development"), ("DEMO_MODE", "true"), ("PORT", "70000")])
def test_bootstrap_rejects_invalid_production_settings(bootstrap, monkeypatch, key, value):
    monkeypatch.setenv(key, value)
    with pytest.raises(RuntimeError):
        bootstrap.prepare_environment()


def test_production_settings_cannot_be_changed_by_a_loopback_caller(monkeypatch):
    from app.core.config import settings
    from app.main import app
    from tests.conftest import register_and_login

    with TestClient(app, client=("127.0.0.1", 12345), base_url="http://localhost") as client:
        register_and_login(client, "production_settings")
        assert client.get("/api/v1/settings/llm").status_code == 200
        monkeypatch.setattr(settings, "app_env", "production")
        assert client.get("/api/v1/settings/llm").status_code == 403
