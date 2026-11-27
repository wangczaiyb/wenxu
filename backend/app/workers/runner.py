"""Single worker loop. Claims QUEUED jobs atomically so multiple processes never double-run."""
import logging
import threading
import time
import traceback
import multiprocessing
import os
import socket

from sqlalchemy import update

from app.infrastructure.database.session import SessionLocal
from app.models import Job, utcnow
from app.services.jobs import mark_success
from app.workers.executors import execute_job

logger = logging.getLogger("doculab.worker")


def _fail_owned_attempt(db, job_id, started_at, message):
    statement = update(Job).where(Job.id == job_id, Job.status == "RUNNING")
    lease_value = Job.input_data["_worker_lease"]["started_at"].as_string()
    statement = statement.where(lease_value == started_at if started_at is not None else lease_value.is_(None))
    result = db.execute(statement.values(status="FAILED", error_message=message[:2000], completed_at=utcnow())
                        .execution_options(synchronize_session=False))
    db.commit()
    db.expire_all()
    return result.rowcount == 1


def _pid_alive(pid):
    if not isinstance(pid, int) or pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
        kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
        handle = kernel.OpenProcess(0x1000, False, pid)
        if not handle:
            return ctypes.get_last_error() == 5  # Access denied: do not steal its work.
        try:
            code = wintypes.DWORD()
            return not kernel.GetExitCodeProcess(handle, ctypes.byref(code)) or code.value == 259
        finally:
            kernel.CloseHandle(handle)
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def recover_interrupted_jobs(db):
    """Recover only leased chart jobs whose worker on this host is provably gone."""
    from app.infrastructure.storage.batch import cleanup_batch, batch_pids
    count = 0
    for job in db.query(Job).filter(Job.status == "RUNNING", Job.job_type == "chart_generate"):
        lease = (job.input_data or {}).get("_worker_lease") or {}
        if lease.get("host") != socket.gethostname() or _pid_alive(lease.get("pid")):
            continue
        try:
            children = batch_pids(job.id)
        except (ValueError, OSError):
            logger.exception("cannot verify renderer lease; recovery deferred: %s", job.id)
            continue
        if any(_pid_alive(pid) for pid in children):
            continue
        if not _fail_owned_attempt(db, job.id, lease.get("started_at"), "渲染服务已中断；旧图保持不变，可重试此任务"):
            continue
        try:
            cleanup_batch(job.id)
        except Exception:
            logger.exception("interrupted output cleanup deferred: %s", job.id)
        count += 1
    return count


def _chart_process(job_id: str, sender, started_at=None):
    """A fresh process owns Matplotlib's global state and can be terminated safely."""
    db = SessionLocal()
    try:
        job = db.get(Job, job_id)
        from app.infrastructure.storage.batch import output_batch
        with output_batch(job_id, started_at):
            db.refresh(job)
            if job.status != "RUNNING" or (job.input_data or {}).get("_worker_lease", {}).get("started_at") != started_at:
                raise RuntimeError("任务已中断或被取消，已停止渲染")
            result = execute_job(db, job)
            db.refresh(job)
            if job.status == "RUNNING":
                mark_success(db, job, result or {})
        sender.send({"ok": True})
    except Exception as exc:
        db.rollback()
        logger.error("isolated render failed: %s", exc, exc_info=True)
        sender.send({"ok": False, "error": str(exc)})
    finally:
        db.close()
        sender.close()


def _run_chart_process(job_id: str, started_at=None):
    from app.core.config import settings
    ctx = multiprocessing.get_context("spawn")
    receiver, sender = ctx.Pipe(duplex=False)
    process = ctx.Process(target=_chart_process, args=(job_id, sender, started_at), daemon=True)
    process.start()
    sender.close()
    try:
        if not receiver.poll(max(1, settings.chart_render_timeout_seconds)):
            raise TimeoutError("图表渲染超时，请减少数据或降低尺寸/DPI后重试")
        try:
            message = receiver.recv()
        except EOFError as exc:
            raise RuntimeError("图表渲染进程异常退出，请降低尺寸或重试") from exc
        if not message.get("ok"):
            raise RuntimeError(message.get("error") or "图表渲染失败")
    finally:
        receiver.close()
        if process.is_alive():
            process.join(timeout=1)
        if process.is_alive():
            process.terminate()
        process.join(timeout=5)
        process.close()
        from app.infrastructure.storage.batch import cleanup_batch
        if started_at is not None:
            cleanup_batch(job_id, started_at)


def claim_one(db) -> Job | None:
    job = db.query(Job).filter(Job.status == "QUEUED").order_by(Job.created_at).first()
    if not job:
        return None
    result = db.execute(
        update(Job).where(Job.id == job.id, Job.status == "QUEUED").values(
            status="RUNNING", progress=5,
            input_data={**(job.input_data or {}), "_worker_lease": {
                "pid": os.getpid(), "host": socket.gethostname(), "started_at": utcnow().isoformat(),
            }},
        )
    )
    db.commit()
    if result.rowcount == 1:
        db.refresh(job)
        return job
    return None


def run_once(db, *, isolate_charts: bool = False) -> bool:
    job = claim_one(db)
    if not job:
        return False
    started_at = (job.input_data or {}).get("_worker_lease", {}).get("started_at")
    try:
        if isolate_charts and job.job_type == "chart_generate":
            _run_chart_process(job.id, started_at)
            db.refresh(job)
            return True
        if job.job_type == "chart_generate":
            from app.infrastructure.storage.batch import output_batch
            with output_batch(job.id, started_at):
                result = execute_job(db, job)
        else:
            result = execute_job(db, job)
        db.refresh(job)
        if job.status == "RUNNING":
            mark_success(db, job, result or {})
    except Exception as exc:
        logger.error("job %s failed: %s\n%s", job.id, exc, traceback.format_exc())
        db.rollback()
        _fail_owned_attempt(db, job.id, started_at, str(exc))
    return True


class WorkerThread(threading.Thread):
    def __init__(self, poll_interval: float = 0.3):
        super().__init__(daemon=True, name="doculab-worker")
        self.poll_interval = poll_interval
        self._stop_event = threading.Event()

    def run(self):
        logger.info("in-process worker started")
        last_recovery = 0.0
        while not self._stop_event.is_set():
            db = SessionLocal()
            try:
                if time.monotonic() - last_recovery >= 5:
                    recover_interrupted_jobs(db)
                    last_recovery = time.monotonic()
                progressed = run_once(db, isolate_charts=True)
            except Exception:
                logger.error("worker loop error:\n%s", traceback.format_exc())
                progressed = False
            finally:
                db.close()
            if not progressed:
                self._stop_event.wait(self.poll_interval)

    def stop(self):
        self._stop_event.set()


def main():
    logging.basicConfig(level=logging.INFO)
    logger.info("standalone worker started (Ctrl+C to stop)")
    db = SessionLocal()
    try:
        last_recovery = 0.0
        while True:
            if time.monotonic() - last_recovery >= 5:
                recover_interrupted_jobs(db)
                last_recovery = time.monotonic()
            if not run_once(db, isolate_charts=True):
                time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        db.close()


if __name__ == "__main__":
    main()
