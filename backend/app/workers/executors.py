"""Job executors: dispatch persisted jobs to the real engines."""
from sqlalchemy.orm import Session

from app.models import Job


def execute_job(db: Session, job: Job) -> dict:
    t = job.job_type
    data = job.input_data or {}
    if t == "format_apply":
        from app.engines.document.applier import apply_format_job

        return apply_format_job(db, job)
    if t == "chart_generate":
        from app.engines.visual.generator import generate_chart_job

        return generate_chart_job(db, job)
    if t == "table_convert":
        from app.engines.table.three_line import convert_table_job

        return convert_table_job(db, job)
    if t == "audit_run":
        from app.engines.audit.checker import run_audit_job

        return run_audit_job(db, job)
    if t == "agent_task":
        from app.agents.orchestrator import execute_agent_job

        return execute_agent_job(db, job)
    raise ValueError(f"未注册的任务类型: {t}")