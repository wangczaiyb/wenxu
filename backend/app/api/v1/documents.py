from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_owned_file
from app.core.errors import AppError, NotFoundError, ValidationError
from app.core.response import envelope, rid
from app.engines.document.diff import compute_diff
from app.engines.document.parser import parse_document
from app.engines.document.rules import APPLY_SCOPES, RuleSet
from app.infrastructure.database.session import get_db
from app.infrastructure.storage import local as storage
from app.models import DocumentAnalysis, DocumentVersion, File, Template, TemplateVersion, User
from app.services.jobs import create_job, job_data

router = APIRouter(prefix="/documents", tags=["documents"])


def _docx_file(db, file_id, user):
    f = get_owned_file(db, file_id, user)
    if not f.original_name.lower().endswith(".docx"):
        raise ValidationError("该接口仅支持 DOCX 文件")
    return f


def _resolve_ruleset(db: Session, user: User, ruleset: dict | None, template_id: str | None) -> RuleSet:
    if template_id:
        t = db.get(Template, template_id)
        if not t:
            raise NotFoundError("模板不存在")
        if not t.is_builtin and t.owner_id != user.id:
            raise AppError("无权使用该模板", code=403, http_status=403)
        tv = db.scalar(select(TemplateVersion).where(TemplateVersion.template_id == t.id, TemplateVersion.version == t.current_version))
        if not tv:
            raise NotFoundError("模板规则版本不存在")
        base = RuleSet.model_validate(tv.rule_config)
        if ruleset:
            overlay = RuleSet.model_validate(ruleset)
            merged = base.model_dump(exclude_none=True)
            for key, style in overlay.styles.items():
                merged.setdefault("styles", {})[key] = style.model_dump(exclude_none=True)
            if overlay.page:
                merged["page"] = overlay.page.model_dump(exclude_none=True)
            return RuleSet.model_validate(merged)
        return base
    if ruleset:
        return RuleSet.model_validate(ruleset)
    raise ValidationError("必须提供 ruleset 或 template_id")


class DiffRequest(BaseModel):
    ruleset: dict | None = None
    template_id: str | None = None
    scope: str = "all"


class ApplyRequest(DiffRequest):
    source_file_id: str | None = None


class CorrectRequest(BaseModel):
    element_id: str
    element_type: str = Field(pattern=r"^(title|heading_1|heading_2|heading_3|body|figure_caption|table_caption|references|figure|empty)$")


@router.post("/{file_id}/analyze")
def analyze(file_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    f = _docx_file(db, file_id, user)
    data = storage.read_bytes(f.storage_key)
    parsed = parse_document(data)
    existing = db.scalar(select(DocumentAnalysis).where(DocumentAnalysis.file_id == f.id).order_by(DocumentAnalysis.created_at.desc()))
    if existing:
        existing.structure = parsed["structure"]
        existing.styles = parsed["styles"]
        analysis = existing
    else:
        analysis = DocumentAnalysis(file_id=f.id, structure=parsed["structure"], styles=parsed["styles"])
        db.add(analysis)
    db.commit()
    return envelope({"analysis_id": analysis.id, "structure": parsed["structure"], "styles": parsed["styles"]}, "解析完成", rid(request))


def _latest_analysis(db, file_id) -> DocumentAnalysis:
    analysis = db.scalar(select(DocumentAnalysis).where(DocumentAnalysis.file_id == file_id).order_by(DocumentAnalysis.created_at.desc()))
    if not analysis:
        raise NotFoundError("请先解析文档")
    return analysis


@router.get("/{file_id}/structure")
def structure(file_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _docx_file(db, file_id, user)
    return envelope(_latest_analysis(db, file_id).structure, request_id=rid(request))


@router.get("/{file_id}/styles")
def styles(file_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _docx_file(db, file_id, user)
    return envelope(_latest_analysis(db, file_id).styles, request_id=rid(request))


@router.post("/{file_id}/structure/correct")
def correct_structure(file_id: str, body: CorrectRequest, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _docx_file(db, file_id, user)
    analysis = _latest_analysis(db, file_id)
    structure_data = dict(analysis.structure)
    found = False
    for el in structure_data.get("elements", []):
        if el.get("element_id") == body.element_id:
            el["element_type"] = body.element_type
            el["recognition_basis"] = "用户人工修正"
            el["recognition_confidence"] = "high"
            if body.element_type.startswith("heading_"):
                el["heading_level"] = int(body.element_type[-1])
            found = True
            break
    if not found:
        raise NotFoundError("结构元素不存在")
    analysis.structure = structure_data
    from sqlalchemy.orm.attributes import flag_modified
    flag_modified(analysis, "structure")
    db.commit()
    return envelope(structure_data, "已人工修正", rid(request))


@router.post("/{file_id}/format/diff")
def format_diff(file_id: str, body: DiffRequest, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _docx_file(db, file_id, user)
    if body.scope not in APPLY_SCOPES:
        raise ValidationError(f"未知应用范围: {body.scope}")
    ruleset = _resolve_ruleset(db, user, body.ruleset, body.template_id)
    analysis = _latest_analysis(db, file_id)
    result = compute_diff(analysis.structure, ruleset, body.scope)
    return envelope(result, "差异计算完成", rid(request))


@router.post("/{file_id}/format/apply")
def format_apply(file_id: str, body: ApplyRequest, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    f = _docx_file(db, file_id, user)
    if body.scope not in APPLY_SCOPES:
        raise ValidationError(f"未知应用范围: {body.scope}")
    ruleset = _resolve_ruleset(db, user, body.ruleset, body.template_id)
    source_id = body.source_file_id or f.id
    if source_id != f.id:
        _docx_file(db, source_id, user)
    job = create_job(db, user, "format_apply", {
        "file_id": f.id,
        "source_file_id": source_id,
        "ruleset": ruleset.model_dump(exclude_none=True),
        "scope": body.scope,
    }, project_id=f.project_id)
    return envelope({"job": job_data(job)}, "格式处理任务已创建", rid(request))


@router.get("/{file_id}/versions")
def versions(file_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _docx_file(db, file_id, user)
    vs = db.scalars(select(DocumentVersion).where(DocumentVersion.source_file_id == file_id).order_by(DocumentVersion.version_number.desc())).all()
    from app.api.v1.projects import file_data
    out = []
    for v in vs:
        out_file = db.get(File, v.output_file_id)
        out.append({
            "id": v.id,
            "version_number": v.version_number,
            "output_file": file_data(out_file) if out_file else None,
            "operation_config": v.operation_config,
            "created_at": v.created_at.isoformat(),
        })
    return envelope(out, request_id=rid(request))