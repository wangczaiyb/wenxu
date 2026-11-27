from sqlalchemy.orm import Session

from app.models import Job, User, utcnow


def create_job(db: Session, user: User, job_type: str, input_data: dict, project_id: str | None = None, status: str = "QUEUED") -> Job:
    job = Job(user_id=user.id, project_id=project_id, job_type=job_type, input_data=input_data, status=status)
    db.add(job)
    db.commit()
    return job


def job_data(j: Job) -> dict:
    return {
        "id": j.id,
        "project_id": j.project_id,
        "job_type": j.job_type,
        "status": j.status,
        "progress": j.progress,
        "input_data": j.input_data,
        "result_data": j.result_data,
        "error_message": j.error_message,
        "retry_count": j.retry_count,
        "created_at": j.created_at.isoformat(),
        "completed_at": j.completed_at.isoformat() if j.completed_at else None,
    }


def mark_running(db: Session, job: Job):
    job.status = "RUNNING"
    job.progress = 5
    db.commit()


def mark_success(db: Session, job: Job, result: dict):
    job.status = "SUCCEEDED"
    job.progress = 100
    job.result_data = result
    job.error_message = ""
    job.completed_at = utcnow()
    db.commit()


def mark_failed(db: Session, job: Job, error: str):
    job.status = "FAILED"
    job.error_message = error[:2000]
    job.completed_at = utcnow()
    db.commit()