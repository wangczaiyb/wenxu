import os
import sys
import tempfile
import uuid
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

_TMP = tempfile.mkdtemp(prefix="doculab_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{_TMP}/test.db"
os.environ["STORAGE_ROOT"] = f"{_TMP}/storage"
os.environ["SECRET_KEY"] = "test-secret-key"
os.environ["WORKER_IN_PROCESS"] = "false"
os.environ["LLM_API_KEY"] = ""
os.environ["LLM_BASE_URL"] = ""
os.environ["LLM_MODEL"] = ""
os.environ["DEMO_MODE"] = "false"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.infrastructure.database.session import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.services.seed import seed_builtin  # noqa: E402
from app.workers.runner import run_once  # noqa: E402

SAMPLES = BACKEND.parent / "samples"


@pytest.fixture(scope="session", autouse=True)
def _setup_db():
    Base.metadata.create_all(engine)
    db = SessionLocal()
    seed_builtin(db)
    db.close()
    yield
    engine.dispose()


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


def register_and_login(client, username="tester", password="test1234"):
    """Register through the real API without requiring SMTP configuration."""
    from sqlalchemy import delete

    from app.infrastructure.database.session import SessionLocal
    from app.models import AuthRateLimit

    db = SessionLocal()
    db.execute(delete(AuthRateLimit))
    db.commit()
    db.close()

    username = f"{username}_{uuid.uuid4().hex[:10]}"
    email = f"{username}@test.com"
    r = client.post("/api/v1/auth/register", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    r = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return r.json()["data"]


@pytest.fixture()
def auth(client):
    register_and_login(client)
    return client


@pytest.fixture()
def other_client():
    with TestClient(app) as c:
        register_and_login(c, username="other_user")
        yield c


def upload(client, path: Path, project_id=None):
    with open(path, "rb") as f:
        data = {"project_id": project_id} if project_id else {}
        r = client.post("/api/v1/files/upload", files={"file": (path.name, f)}, data=data)
    assert r.status_code == 200, r.text
    return r.json()["data"]


def run_jobs_until(job_id: str, max_steps=50) -> dict:
    """Drive the single worker synchronously until the job reaches a terminal state."""
    for _ in range(max_steps):
        db = SessionLocal()
        try:
            from app.models import Job

            job = db.get(Job, job_id)
            if job.status in ("SUCCEEDED", "FAILED", "CANCELLED"):
                from app.services.jobs import job_data

                return job_data(job)
            progressed = run_once(db)
        finally:
            db.close()
        if not progressed:
            break
    db = SessionLocal()
    try:
        from app.models import Job
        from app.services.jobs import job_data

        return job_data(db.get(Job, job_id))
    finally:
        db.close()


def ok(r):
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["success"] is True, body
    return body["data"]