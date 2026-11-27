import json
import socket

from app.infrastructure.database.session import SessionLocal
from app.infrastructure.storage import local as storage
from app.infrastructure.storage.batch import output_batch, cleanup_batch
from app.models import File, Job, User
from app.workers import runner


def test_batch_removes_uncommitted_files_and_partial_writes():
    key = None
    with output_batch("test-interrupted"):
        key = storage.save_bytes("charts", b"not committed", ".svg", "orphan")
        path = storage.settings.storage_path / key
        path.with_name(path.name + ".123.tmp").write_bytes(b"partial")
    assert not path.exists()
    assert not path.with_name(path.name + ".123.tmp").exists()
    assert not (storage.settings.storage_path / "temp/job-test-interrupted.json").exists()


def test_batch_preserves_committed_outputs_and_never_sweeps_uploads(auth):
    with SessionLocal() as db:
        user = db.query(User).first()
        original = storage.save_bytes("originals", b"original", ".csv", "protected")
        with output_batch("test-committed"):
            key = storage.save_bytes("charts", b"committed", ".svg", "published")
            db.add(File(owner_id=user.id, original_name="published.svg", storage_key=key, file_size=9))
            db.commit()
        assert (storage.settings.storage_path / key).read_bytes() == b"committed"
        assert (storage.settings.storage_path / original).read_bytes() == b"original"
        # Test owns its temporary fixtures; remove them without touching other records.
        db.query(File).filter(File.storage_key == key).delete()
        db.commit()
        storage.delete_key(key)
        storage.delete_key(original)


def test_recovery_only_claims_dead_same_host_leases(auth, monkeypatch):
    monkeypatch.setattr(runner, "_pid_alive", lambda pid: pid == 123)
    with SessionLocal() as db:
        user = db.query(User).first()
        def new_job(lease):
            job = Job(user_id=user.id, job_type="chart_generate", status="RUNNING",
                      input_data={"_worker_lease": lease} if lease is not None else {})
            db.add(job)
            return job
        dead = new_job({"pid": 999, "host": socket.gethostname()})
        live = new_job({"pid": 123, "host": socket.gethostname()})
        foreign = new_job({"pid": 999, "host": "another-host"})
        legacy = new_job(None)
        db.commit()
        assert runner.recover_interrupted_jobs(db) == 1
        assert db.get(Job, dead.id).status == "FAILED"
        for job in (live, foreign, legacy):
            assert db.get(Job, job.id).status == "RUNNING"
        for job in (dead, live, foreign, legacy):
            db.delete(job)
        db.commit()


def test_recovery_does_not_steal_live_child_of_dead_parent(auth, monkeypatch):
    monkeypatch.setattr(runner, "_pid_alive", lambda pid: pid == 456)
    with SessionLocal() as db:
        user = db.query(User).first()
        job = Job(user_id=user.id, job_type="chart_generate", status="RUNNING",
                  input_data={"_worker_lease": {"host": socket.gethostname(), "pid": 999}})
        db.add(job)
        db.commit()
        journal = storage.settings.storage_path / "temp" / f"job-{job.id}.json"
        journal.parent.mkdir(parents=True, exist_ok=True)
        journal.write_text(json.dumps({"job_id": job.id, "pid": 456, "keys": []}), encoding="utf-8")
        try:
            runner.recover_interrupted_jobs(db)
            db.refresh(job)
            assert job.status == "RUNNING"
            assert journal.exists()
        finally:
            journal.unlink(missing_ok=True)
            db.delete(job)
            db.commit()


def test_cleanup_rejects_journal_path_escape(tmp_path):
    journal = storage.settings.storage_path / "temp/job-invalid-path.json"
    journal.parent.mkdir(parents=True, exist_ok=True)
    journal.write_text(json.dumps({"keys": ["../originals/protected.csv"]}), encoding="utf-8")
    try:
        import pytest
        with pytest.raises(ValueError, match="Invalid generated"):
            cleanup_batch("invalid-path")
    finally:
        journal.unlink(missing_ok=True)


def test_atomic_storage_failure_leaves_no_partial_output(monkeypatch):
    def fail_replace(*args):
        raise OSError("disk failure")
    monkeypatch.setattr(storage.os, "replace", fail_replace)
    import pytest
    with pytest.raises(OSError, match="disk failure"):
        storage.save_bytes("charts", b"abc", ".png", "partial-test")
    assert not list((storage.settings.storage_path / "charts").glob("partial-test*"))


def test_obsolete_worker_failure_cannot_fail_new_attempt(auth, monkeypatch):
    with SessionLocal() as db:
        user = db.query(User).first()
        job = Job(user_id=user.id, job_type="chart_generate", input_data={})
        db.add(job)
        db.commit()
        job_id = job.id
    def reclaimed(session, claimed):
        with SessionLocal() as newer:
            row = newer.get(Job, claimed.id)
            row.input_data = {**row.input_data, "_worker_lease": {
                "pid": 123, "host": socket.gethostname(), "started_at": "new-attempt",
            }}
            newer.commit()
        raise RuntimeError("old attempt failed after reclaim")
    monkeypatch.setattr(runner, "execute_job", reclaimed)
    with SessionLocal() as db:
        runner.run_once(db)
        saved = db.get(Job, job_id)
        assert saved.status == "RUNNING"
        assert saved.input_data["_worker_lease"]["started_at"] == "new-attempt"
        db.delete(saved)
        db.commit()


def test_attempt_journal_cleanup_does_not_touch_a_new_attempt():
    from app.infrastructure.storage.batch import _journal
    first = storage.save_bytes("charts", b"first", ".svg", "first-attempt")
    second = storage.save_bytes("charts", b"second", ".svg", "second-attempt")
    for attempt, key in [("first", first), ("second", second)]:
        path = _journal("same-job", attempt)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"job_id": "same-job", "attempt": attempt, "pid": 999, "keys": [key]}), encoding="utf-8")
    cleanup_batch("same-job", "first")
    assert not (storage.settings.storage_path / first).exists()
    assert (storage.settings.storage_path / second).exists()
    assert _journal("same-job", "second").exists()
    cleanup_batch("same-job", "second")
    assert not (storage.settings.storage_path / second).exists()
