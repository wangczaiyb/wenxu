from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.v1.projects import file_data, job_data, project_data
from app.core.config import settings
from app.core.response import envelope, rid
from app.infrastructure.database.session import get_db
from app.models import File, Job, Project, User

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary")
def summary(request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    recent_projects = db.scalars(select(Project).where(Project.user_id == user.id).order_by(Project.updated_at.desc()).limit(6)).all()
    recent_files = db.scalars(select(File).where(File.owner_id == user.id).order_by(File.created_at.desc()).limit(8)).all()
    recent_jobs = db.scalars(select(Job).where(Job.user_id == user.id).order_by(Job.created_at.desc()).limit(8)).all()
    return envelope({
        "projects": [project_data(db, p) for p in recent_projects],
        "files": [file_data(f) for f in recent_files],
        "jobs": [job_data(j) for j in recent_jobs],
        "llm_configured": settings.llm_configured,
    }, request_id=rid(request))