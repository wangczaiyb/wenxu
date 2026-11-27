from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_owned_project
from app.core.errors import AppError
from app.core.response import envelope, rid
from app.infrastructure.database.session import get_db
from app.infrastructure.storage import local as storage
from app.models import ChartSpec, Diagram, DocumentVersion, File, Job, Project, User
from app.schemas.common import ProjectCreate, ProjectUpdate

router = APIRouter(prefix="/projects", tags=["projects"])


def project_data(db: Session, p: Project) -> dict:
    file_count = db.scalar(select(func.count(File.id)).where(File.project_id == p.id)) or 0
    return {
        "id": p.id,
        "name": p.name,
        "project_type": p.project_type,
        "description": p.description,
        "status": p.status,
        "file_count": file_count,
        "created_at": p.created_at.isoformat(),
        "updated_at": p.updated_at.isoformat(),
    }


@router.post("")
def create_project(body: ProjectCreate, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = Project(user_id=user.id, name=body.name, project_type=body.project_type, description=body.description)
    db.add(p)
    db.commit()
    return envelope(project_data(db, p), "项目创建成功", rid(request))


@router.get("")
def list_projects(
    request: Request,
    q: str = "",
    project_type: str = "",
    status: str = "",
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(Project).where(Project.user_id == user.id)
    if q:
        stmt = stmt.where(Project.name.contains(q))
    if project_type:
        stmt = stmt.where(Project.project_type == project_type)
    if status:
        stmt = stmt.where(Project.status == status)
    stmt = stmt.order_by(Project.updated_at.desc())
    projects = db.scalars(stmt).all()
    return envelope([project_data(db, p) for p in projects], request_id=rid(request))


@router.get("/{project_id}")
def get_project(project_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = get_owned_project(db, project_id, user)
    files = db.scalars(select(File).where(File.project_id == p.id).order_by(File.created_at.desc())).all()
    jobs = db.scalars(select(Job).where(Job.project_id == p.id).order_by(Job.created_at.desc()).limit(20)).all()
    return envelope(
        {
            "project": project_data(db, p),
            "files": [file_data(f) for f in files],
            "jobs": [job_data(j) for j in jobs],
        },
        request_id=rid(request),
    )


def file_data(f: File) -> dict:
    return {
        "id": f.id,
        "project_id": f.project_id,
        "original_name": f.original_name,
        "mime_type": f.mime_type,
        "file_size": f.file_size,
        "sha256": f.sha256,
        "source_file_id": f.source_file_id,
        "created_at": f.created_at.isoformat(),
    }


def job_data(j: Job) -> dict:
    return {
        "id": j.id,
        "project_id": j.project_id,
        "job_type": j.job_type,
        "status": j.status,
        "progress": j.progress,
        "result_data": j.result_data,
        "error_message": j.error_message,
        "retry_count": j.retry_count,
        "created_at": j.created_at.isoformat(),
        "completed_at": j.completed_at.isoformat() if j.completed_at else None,
    }


@router.patch("/{project_id}")
def update_project(project_id: str, body: ProjectUpdate, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = get_owned_project(db, project_id, user)
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(p, field, value)
    db.commit()
    return envelope(project_data(db, p), "项目已更新", rid(request))


@router.delete("/{project_id}")
def delete_project(project_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = get_owned_project(db, project_id, user)
    running = db.scalar(
        select(func.count(Job.id)).where(Job.project_id == p.id, Job.status.in_(["QUEUED", "RUNNING", "WAITING_CONFIRMATION"]))
    )
    if running:
        raise AppError("项目存在进行中的任务，请先取消或等待完成")
    files = db.scalars(select(File).where(File.project_id == p.id)).all()
    referenced = set()
    for cs in db.scalars(select(ChartSpec).where(ChartSpec.owner_id == user.id)).all():
        referenced.add(cs.source_file_id)
    for dv in db.scalars(select(DocumentVersion)).all():
        referenced.add(dv.source_file_id)
        referenced.add(dv.output_file_id)
    for f in files:
        if f.id not in referenced:
            storage.delete_key(f.storage_key)
        db.delete(f)
    for cs in db.scalars(select(ChartSpec).where(ChartSpec.project_id == p.id)).all():
        db.delete(cs)
    for d in db.scalars(select(Diagram).where(Diagram.project_id == p.id)).all():
        db.delete(d)
    for j in db.scalars(select(Job).where(Job.project_id == p.id)).all():
        db.delete(j)
    db.delete(p)
    db.commit()
    return envelope(None, "项目已删除", rid(request))