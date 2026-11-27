from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.errors import AppError, NotFoundError, PermissionError_
from app.core.response import envelope, rid
from app.infrastructure.database.session import get_db
from app.models import Job, User
from app.services.jobs import job_data

router = APIRouter(prefix="/jobs", tags=["jobs"])


def _owned(db: Session, job_id: str, user: User) -> Job:
    job = db.get(Job, job_id)
    if not job:
        raise NotFoundError("任务不存在")
    if job.user_id != user.id:
        raise PermissionError_()
    return job


@router.get("")
def list_jobs(request: Request, project_id: str = "", status: str = "", user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = select(Job).where(Job.user_id == user.id)
    if project_id:
        stmt = stmt.where(Job.project_id == project_id)
    if status:
        stmt = stmt.where(Job.status == status)
    jobs = db.scalars(stmt.order_by(Job.created_at.desc()).limit(100)).all()
    return envelope([job_data(j) for j in jobs], request_id=rid(request))


@router.get("/{job_id}")
def get_job(job_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return envelope(job_data(_owned(db, job_id, user)), request_id=rid(request))


@router.post("/{job_id}/retry")
def retry_job(job_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    job = _owned(db, job_id, user)
    if job.status not in ("FAILED", "CANCELLED"):
        raise AppError("只有失败或已取消的任务可以重试")
    job.status = "QUEUED"
    job.retry_count += 1
    job.error_message = ""
    job.progress = 0
    job.result_data = {}
    job.completed_at = None
    db.commit()
    return envelope(job_data(job), "任务已重新排队", rid(request))


@router.post("/{job_id}/cancel")
def cancel_job(job_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    job = _owned(db, job_id, user)
    if job.status not in ("QUEUED", "WAITING_CONFIRMATION"):
        raise AppError("任务已在执行或已结束，无法取消")
    job.status = "CANCELLED"
    db.commit()
    return envelope(job_data(job), "任务已取消", rid(request))