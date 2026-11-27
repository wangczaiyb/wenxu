from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_owned_file
from app.agents.planner import build_plan, validate_plan
from app.core.errors import AppError, NotFoundError, PermissionError_
from app.core.response import envelope, rid
from app.infrastructure.database.session import get_db
from app.infrastructure.llm.adapter import llm_status
from app.models import AgentRun, File, Job, User
from app.services.jobs import create_job, job_data

router = APIRouter(prefix="/agents", tags=["agents"])


class TaskCreate(BaseModel):
    instruction: str = Field(min_length=1, max_length=2000)
    file_ids: list[str] = Field(default_factory=list)
    project_id: str | None = None


def _owned_job(db, job_id, user) -> Job:
    job = db.get(Job, job_id)
    if not job or job.job_type != "agent_task":
        raise NotFoundError("任务不存在")
    if job.user_id != user.id:
        raise PermissionError_()
    return job


def task_data(db, job: Job) -> dict:
    run = db.scalar(select(AgentRun).where(AgentRun.job_id == job.id))
    return {
        "job": job_data(job),
        "run": {
            "id": run.id,
            "instruction": run.user_instruction,
            "execution_plan": run.execution_plan,
            "model_name": run.model_name,
            "status": run.status,
            "events": run.events,
        } if run else None,
    }


@router.get("/status")
def status(request: Request):
    return envelope(llm_status(), request_id=rid(request))


@router.post("/tasks")
def create_task(body: TaskCreate, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    files = []
    for fid in body.file_ids:
        f = get_owned_file(db, fid, user)
        files.append({"id": f.id, "original_name": f.original_name})
    if not files:
        recent = db.scalars(select(File).where(File.owner_id == user.id).order_by(File.created_at.desc()).limit(10)).all()
        files = [{"id": f.id, "original_name": f.original_name} for f in recent]
    plan = build_plan(body.instruction, files)
    errors = validate_plan(plan)
    if errors:
        plan["notes"] = plan.get("notes", []) + errors
    job = create_job(db, user, "agent_task", {"plan": plan, "file_ids": [f["id"] for f in files]}, project_id=body.project_id, status="WAITING_CONFIRMATION")
    run = AgentRun(job_id=job.id, user_instruction=body.instruction, execution_plan=plan, model_name=plan["llm"].get("model") or "deterministic-rules", status="waiting_confirmation")
    db.add(run)
    db.commit()
    return envelope(task_data(db, job), "任务计划已生成，请确认后执行", rid(request))


@router.get("/tasks")
def list_tasks(request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    jobs = db.scalars(select(Job).where(Job.user_id == user.id, Job.job_type == "agent_task").order_by(Job.created_at.desc()).limit(50)).all()
    return envelope([task_data(db, j) for j in jobs], request_id=rid(request))


@router.get("/tasks/{job_id}")
def get_task(job_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return envelope(task_data(db, _owned_job(db, job_id, user)), request_id=rid(request))


@router.post("/tasks/{job_id}/confirm")
def confirm(job_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    job = _owned_job(db, job_id, user)
    if job.status != "WAITING_CONFIRMATION":
        raise AppError("任务不在待确认状态")
    run = db.scalar(select(AgentRun).where(AgentRun.job_id == job.id))
    if run and not run.execution_plan.get("steps"):
        raise AppError("计划为空，无法执行。请补充文件或更明确的指令")
    job.status = "QUEUED"
    if run:
        run.status = "queued"
    db.commit()
    return envelope(task_data(db, job), "任务已确认，开始执行", rid(request))


@router.post("/tasks/{job_id}/cancel")
def cancel(job_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    job = _owned_job(db, job_id, user)
    if job.status not in ("WAITING_CONFIRMATION", "QUEUED"):
        raise AppError("任务已在执行或已结束，无法取消")
    job.status = "CANCELLED"
    run = db.scalar(select(AgentRun).where(AgentRun.job_id == job.id))
    if run:
        run.status = "cancelled"
    db.commit()
    return envelope(task_data(db, job), "任务已取消", rid(request))


@router.get("/tasks/{job_id}/events")
def events(job_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    job = _owned_job(db, job_id, user)
    run = db.scalar(select(AgentRun).where(AgentRun.job_id == job.id))
    return envelope({"status": job.status, "progress": job.progress, "events": run.events if run else [], "result_data": job.result_data, "error_message": job.error_message}, request_id=rid(request))