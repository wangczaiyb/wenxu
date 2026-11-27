from tests.conftest import SAMPLES, ok, run_jobs_until, upload


def test_job_lifecycle(auth):
    f = upload(auth, SAMPLES / "thesis_messy.docx")
    created = ok(auth.post("/api/v1/audits/run", json={"file_id": f["id"]}))
    job_id = created["job"]["id"]
    assert created["job"]["status"] == "QUEUED"
    listed = ok(auth.get("/api/v1/jobs"))
    assert any(j["id"] == job_id for j in listed)
    final = run_jobs_until(job_id)
    assert final["status"] == "SUCCEEDED"
    assert final["progress"] == 100
    assert final["completed_at"]


def test_failed_job_retry(auth):
    f = upload(auth, SAMPLES / "thesis_messy.docx")
    created = ok(auth.post("/api/v1/tables/three-line", json={"file_id": f["id"], "table_index": 99}))
    job_id = created["job"]["id"]
    final = run_jobs_until(job_id)
    assert final["status"] == "FAILED"
    assert final["error_message"]
    retried = ok(auth.post(f"/api/v1/jobs/{job_id}/retry"))
    assert retried["status"] == "QUEUED"
    assert retried["retry_count"] == 1
    final2 = run_jobs_until(job_id)
    assert final2["status"] == "FAILED"  # same invalid input fails again, no duplicate outputs


def test_cancel_queued_job(auth):
    f = upload(auth, SAMPLES / "thesis_messy.docx")
    created = ok(auth.post("/api/v1/audits/run", json={"file_id": f["id"]}))
    job_id = created["job"]["id"]
    ok(auth.post(f"/api/v1/jobs/{job_id}/cancel"))
    final = run_jobs_until(job_id)
    assert final["status"] == "CANCELLED"


def test_retry_succeeded_rejected(auth):
    f = upload(auth, SAMPLES / "thesis_messy.docx")
    created = ok(auth.post("/api/v1/audits/run", json={"file_id": f["id"]}))
    run_jobs_until(created["job"]["id"])
    r = auth.post(f"/api/v1/jobs/{created['job']['id']}/retry")
    assert r.status_code == 400


def test_worker_no_double_claim():
    from app.infrastructure.database.session import SessionLocal
    from app.models import Job, User
    from app.workers.runner import claim_one
    from sqlalchemy import select

    db1, db2 = SessionLocal(), SessionLocal()
    user = db1.scalar(select(User).limit(1))
    job = Job(user_id=user.id, job_type="audit_run", input_data={}, status="QUEUED")
    db1.add(job)
    db1.commit()
    jid = job.id
    c1 = claim_one(db1)
    c2 = claim_one(db2)
    claimed = [c for c in (c1, c2) if c is not None]
    assert len(claimed) == 1 and claimed[0].id == jid
    db1.close()
    db2.close()


def test_job_isolation(auth, other_client):
    f = upload(auth, SAMPLES / "thesis_messy.docx")
    created = ok(auth.post("/api/v1/audits/run", json={"file_id": f["id"]}))
    job_id = created["job"]["id"]
    assert other_client.get(f"/api/v1/jobs/{job_id}").status_code == 403
    assert other_client.post(f"/api/v1/jobs/{job_id}/cancel").status_code == 403
    run_jobs_until(job_id)