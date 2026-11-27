"""Exercise the production entrypoint using a fresh isolated database and HTTPS ASGI client."""
import json
import os
import secrets
import subprocess
import sys
import time
import uuid
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[2]


def main():
    data = ROOT / "docs/publication/runtime" / ("render-check-" + uuid.uuid4().hex)
    data.mkdir(parents=True)
    os.environ.update({
        "APP_ENV": "production", "DEMO_MODE": "false", "SECRET_KEY": secrets.token_hex(32),
        "DATABASE_URL": "sqlite:///" + (data / "wenxu.db").as_posix(),
        "STORAGE_ROOT": str(data / "storage"), "WORKER_IN_PROCESS": "true",
        "LLM_PROVIDER": "", "LLM_API_KEY": "", "LLM_BASE_URL": "", "LLM_MODEL": "",
        "SMTP_HOST": "", "SMTP_FROM_EMAIL": "", "SMTP_PASSWORD": "",
        "CORS_ORIGINS": "https://wenxu.example.test",
    })
    subprocess.run([sys.executable, str(ROOT / "scripts/init_db.py")], cwd=ROOT, check=True)
    sys.path.insert(0, str(ROOT / "backend"))
    from fastapi.testclient import TestClient
    from app.render_app import app

    def payload(response):
        assert response.status_code == 200, (response.status_code, response.text)
        return response.json()["data"]

    checks = []
    email = "render-check-" + uuid.uuid4().hex[:10] + "@example.test"
    password = secrets.token_urlsafe(16)
    with TestClient(app, base_url="https://wenxu.example.test") as client:
        for route in ("/", "/login", "/register", "/dashboard", "/charts", "/diagrams"):
            response = client.get(route)
            assert response.status_code == 200 and "text/html" in response.headers["content-type"]
        checks.append("six_frontend_routes")
        assert client.get("/ready").status_code == 200
        assert client.get("/ready").json()["worker"] == "in-process"
        checks.append("readiness_and_worker")
        for route in ("/api/v1/missing", "/assets/missing.js", "/.env"):
            assert client.get(route).status_code == 404
        checks.append("api_and_private_asset_404s")
        response = client.post("/api/v1/auth/register", json={"email": email, "password": password})
        payload(response)
        cookie = response.headers["set-cookie"].lower()
        assert "secure" in cookie and "httponly" in cookie
        checks.append("production_registration_and_secure_cookie")
        assert client.get("/api/v1/settings/llm").status_code == 403
        checks.append("public_model_settings_denied")
        project = payload(client.post("/api/v1/projects", json={"name": "Render isolated verification", "project_type": "thesis"}))
        source = payload(client.post("/api/v1/files/upload", data={"project_id": project["id"]}, files={
            "file": ("growth.csv", (ROOT / "docs/manual/examples/growth.csv").read_bytes(), "text/csv")
        }))
        checks.append("project_and_csv_upload")
        generated = payload(client.post("/api/v1/charts/generate", json={"source_file_id": source["id"], "spec": {
            "chart_type": "bar", "chart_name": "Render verification", "x_field": "Time", "y_fields": ["Control", "Treatment"],
            "theme_id": "nature", "title": "Synthetic verification", "width_in": 4, "height_in": 3, "dpi": 150,
        }}))
        deadline = time.monotonic() + 120
        while True:
            job = payload(client.get("/api/v1/jobs/" + generated["job"]["id"]))
            if job["status"] in {"SUCCEEDED", "FAILED", "CANCELLED"}:
                assert job["status"] == "SUCCEEDED", job.get("error_message")
                break
            assert time.monotonic() < deadline, "Worker timed out"
            time.sleep(.2)
        chart = next(item for item in payload(client.get("/api/v1/charts")) if item["id"] == job["result_data"]["chart_id"])
        for kind in ("svg", "png", "pdf", "tiff"):
            response = client.get("/api/v1/files/" + chart[kind + "_file_id"] + "/download")
            assert response.status_code == 200 and len(response.content) > 200
            if kind == "svg":
                assert ElementTree.fromstring(response.content).tag.endswith("svg")
            elif kind == "png":
                assert response.content.startswith(b"\x89PNG")
            elif kind == "pdf":
                assert response.content.startswith(b"%PDF")
            else:
                assert response.content[:4] in (b"II*\x00", b"MM\x00*")
        checks.append("real_worker_and_four_valid_export_formats")
        payload(client.post("/api/v1/auth/logout"))
    with TestClient(app, base_url="https://wenxu.example.test") as client:
        payload(client.post("/api/v1/auth/login", json={"email": email, "password": password}))
        assert any(item["id"] == project["id"] for item in payload(client.get("/api/v1/projects")))
        assert client.get("/api/v1/files/" + chart["pdf_file_id"] + "/download").status_code == 200
        checks.append("account_project_and_export_survive_app_lifecycle_restart")
    result = {"passed": True, "checks": checks, "scope": "isolated local HTTPS ASGI client; not a Render deploy or Docker build"}
    (ROOT / "docs/publication/render-production-results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
