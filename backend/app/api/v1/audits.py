from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from app.api.deps import get_current_user, get_owned_file
from app.core.errors import AppError, NotFoundError, PermissionError_
from app.core.response import envelope, rid
from app.engines.audit.checker import apply_issue_fix
from app.infrastructure.database.session import get_db
from app.infrastructure.storage import local as storage
from app.models import AuditReport, User
from app.services.jobs import create_job, job_data

router = APIRouter(prefix="/audits", tags=["audits"])


def _owned_report(db, report_id, user) -> AuditReport:
    r = db.get(AuditReport, report_id)
    if not r:
        raise NotFoundError("检查报告不存在")
    if r.owner_id != user.id:
        raise PermissionError_()
    return r


def report_data(r: AuditReport) -> dict:
    issues = r.issue_details or []
    return {
        "id": r.id,
        "file_id": r.file_id,
        "audit_type": r.audit_type,
        "issue_count": r.issue_count,
        "high_count": sum(1 for i in issues if i["severity"] == "high"),
        "medium_count": sum(1 for i in issues if i["severity"] == "medium"),
        "low_count": sum(1 for i in issues if i["severity"] == "low"),
        "fixed_count": sum(1 for i in issues if i.get("fix_status") == "fixed"),
        "ignored_count": sum(1 for i in issues if i.get("fix_status") == "ignored"),
        "pending_count": sum(1 for i in issues if i.get("fix_status") == "pending"),
        "created_at": r.created_at.isoformat(),
    }


class RunRequest(BaseModel):
    file_id: str
    audit_type: str = "full"


@router.post("/run")
def run_audit(body: RunRequest, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    f = get_owned_file(db, body.file_id, user)
    if not f.original_name.lower().endswith(".docx"):
        raise AppError("质量检查仅支持 DOCX 文件")
    job = create_job(db, user, "audit_run", {"file_id": f.id, "audit_type": body.audit_type}, project_id=f.project_id)
    return envelope({"job": job_data(job)}, "检查任务已创建", rid(request))


@router.get("")
def list_audits(request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rs = db.scalars(select(AuditReport).where(AuditReport.owner_id == user.id).order_by(AuditReport.created_at.desc()).limit(50)).all()
    return envelope([report_data(r) for r in rs], request_id=rid(request))


@router.get("/{report_id}")
def get_report(report_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    r = _owned_report(db, report_id, user)
    return envelope({"report": report_data(r), "issues": r.issue_details}, request_id=rid(request))


@router.get("/{report_id}/issues")
def get_issues(report_id: str, request: Request, severity: str = "", status: str = "", user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    r = _owned_report(db, report_id, user)
    issues = r.issue_details or []
    if severity:
        issues = [i for i in issues if i["severity"] == severity]
    if status:
        issues = [i for i in issues if i.get("fix_status") == status]
    return envelope(issues, request_id=rid(request))


@router.post("/{report_id}/issues/{issue_id}/fix")
def fix_issue(report_id: str, issue_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    r = _owned_report(db, report_id, user)
    issues = list(r.issue_details or [])
    issue = next((i for i in issues if i["issue_id"] == issue_id), None)
    if not issue:
        raise NotFoundError("问题不存在")
    if issue.get("fix_status") == "fixed":
        raise AppError("该问题已修复")
    if not issue.get("can_auto_fix"):
        raise AppError("该问题不支持自动修复，请手动处理")
    # chain fixes on the latest fixed output, never touch the original
    current_file_id = r.file_id
    for i in issues:
        if i.get("fix_status") == "fixed" and i.get("fixed_file_id"):
            current_file_id = i["fixed_file_id"]
    current = get_owned_file(db, current_file_id, user)
    data = storage.read_bytes(current.storage_key)
    try:
        new_data = apply_issue_fix(data, issue)
    except ValueError as e:
        raise AppError(str(e))
    from app.api.v1.files import register_file

    stem = current.original_name.rsplit(".", 1)[0]
    out = register_file(db, user, current.project_id, f"{stem}_fix.docx", new_data, "processed", ".docx", source_file_id=r.file_id)
    issue["fix_status"] = "fixed"
    issue["fixed_file_id"] = out.id
    r.issue_details = issues
    flag_modified(r, "issue_details")
    db.commit()
    return envelope({"issue": issue, "output_file_id": out.id, "download_url": f"/api/v1/files/{out.id}/download"}, "修复已应用并生成新文件", rid(request))


@router.post("/{report_id}/issues/{issue_id}/ignore")
def ignore_issue(report_id: str, issue_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    r = _owned_report(db, report_id, user)
    issues = list(r.issue_details or [])
    issue = next((i for i in issues if i["issue_id"] == issue_id), None)
    if not issue:
        raise NotFoundError("问题不存在")
    issue["fix_status"] = "ignored"
    r.issue_details = issues
    flag_modified(r, "issue_details")
    db.commit()
    return envelope(issue, "已忽略该问题", rid(request))


@router.get("/{report_id}/export")
def export_report(report_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    r = _owned_report(db, report_id, user)
    import json

    from app.api.v1.files import register_file

    payload = {"report": report_data(r), "issues": r.issue_details}
    data = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
    out = register_file(db, user, None, f"audit_report_{r.id[:8]}.json", data, "exports", ".json")
    return envelope({"file_id": out.id, "download_url": f"/api/v1/files/{out.id}/download"}, "检查报告已导出", rid(request))