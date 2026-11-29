"""Crash-safe journals for generated files; original uploads are never swept."""
import json
import os
import re
import hashlib
from contextlib import contextmanager
from contextvars import ContextVar

from app.core.config import settings

_batch = ContextVar("storage_batch", default=None)


def _journal(job_id, attempt=None):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", job_id):
        raise ValueError("Invalid output batch ID")
    suffix = "-" + hashlib.sha256(str(attempt).encode()).hexdigest()[:16] if attempt is not None else ""
    return settings.storage_path / "temp" / f"job-{job_id}{suffix}.json"


def _write(path, document):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".json.new")
    with temporary.open("w", encoding="utf-8") as stream:
        json.dump(document, stream)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)


def batch_pids(job_id):
    """Return the renderer PID, if its durable output journal already exists."""
    legacy = _journal(job_id)
    journals = ([legacy] if legacy.exists() else []) + list(legacy.parent.glob(f"job-{job_id}-*.json"))
    pids = []
    for journal in journals:
        pid = json.loads(journal.read_text(encoding="utf-8")).get("pid")
        if isinstance(pid, int) and pid > 0:
            pids.append(pid)
    return pids


def record_output(key):
    batch = _batch.get()
    if batch is None or not key.startswith("charts/"):
        return
    # Write before allocating the output, so a killed writer is discoverable.
    if key not in batch["keys"]:
        batch["keys"].append(key)
        _write(_journal(batch["job_id"], batch.get("attempt")), batch)


def cleanup_batch(job_id, attempt=None):
    journal = _journal(job_id, attempt)
    journals = [journal]
    if attempt is None:
        journals += list(journal.parent.glob(f"job-{job_id}-*.json"))
    for path in journals:
        _cleanup_journal(path)


def _cleanup_journal(journal):
    from sqlalchemy import select
    from app.infrastructure.database.session import SessionLocal
    from app.models import File

    if not journal.exists():
        journal.with_suffix(".json.new").unlink(missing_ok=True)
        return
    document = json.loads(journal.read_text(encoding="utf-8"))
    root = settings.storage_path.resolve()
    keys = document.get("keys", [])
    # Only paths written by this generated-file batch can be removed.
    with SessionLocal() as db:
        referenced = set(db.scalars(select(File.storage_key).where(File.storage_key.in_(keys))).all())
    for key in keys:
        if not re.fullmatch(r"charts/[A-Za-z0-9_-]+\.[a-z0-9]{1,8}", key):
            raise ValueError("Invalid generated output path in batch journal")
        path = (root / key).resolve()
        if not path.is_relative_to(root / "charts"):
            raise ValueError("Output batch escaped charts directory")
        if key not in referenced:
            path.unlink(missing_ok=True)
        for temporary in path.parent.glob(path.name + ".*.tmp"):
            temporary.unlink(missing_ok=True)
    journal.unlink(missing_ok=True)
    journal.with_suffix(".json.new").unlink(missing_ok=True)


@contextmanager
def output_batch(job_id, attempt=None):
    document = {"job_id": job_id, "attempt": attempt, "pid": os.getpid(), "keys": []}
    _write(_journal(job_id, attempt), document)
    token = _batch.set(document)
    try:
        yield
    finally:
        _batch.reset(token)
        try:
            if attempt is None:
                _cleanup_journal(_journal(job_id))
            else:
                cleanup_batch(job_id, attempt)
        except Exception:
            # The journal remains for recovery. Cleanup must not hide render results.
            import logging
            logging.getLogger(__name__).exception("generated file batch cleanup deferred: %s", job_id)
