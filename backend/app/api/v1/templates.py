from fastapi import APIRouter, Depends, Form, Request, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.errors import AppError, NotFoundError, PermissionError_, ValidationError
from app.core.response import envelope, rid
from app.engines.document.rules import RuleSet
from app.engines.document.template_parser import parse_template
from app.infrastructure.database.session import get_db
from app.infrastructure.storage import local as storage
from app.models import Template, TemplateVersion, User

router = APIRouter(prefix="/templates", tags=["templates"])

CATEGORIES = ("undergraduate", "master", "sci", "chinese_academic", "math_modeling", "startup_plan", "business_plan", "competition", "lab_report")


def template_data(db: Session, t: Template) -> dict:
    return {
        "id": t.id,
        "name": t.name,
        "category": t.category,
        "description": t.description,
        "current_version": t.current_version,
        "is_builtin": t.is_builtin,
        "owner_id": t.owner_id,
        "created_at": t.created_at.isoformat(),
    }


def _owned(t: Template, user: User) -> Template:
    if t.is_builtin:
        raise AppError("内置示例模板不可修改，请先复制为我的模板")
    if t.owner_id != user.id:
        raise PermissionError_()
    return t


class TemplateCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    category: str = "undergraduate"
    description: str = ""
    rule_config: dict


class RulesUpdate(BaseModel):
    rule_config: dict


@router.get("")
def list_templates(request: Request, category: str = "", user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = select(Template).where((Template.is_builtin == True) | (Template.owner_id == user.id))  # noqa: E712
    if category:
        stmt = stmt.where(Template.category == category)
    ts = db.scalars(stmt.order_by(Template.is_builtin.desc(), Template.created_at.desc())).all()
    return envelope([template_data(db, t) for t in ts], request_id=rid(request))


@router.post("")
def create_template(body: TemplateCreate, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if body.category not in CATEGORIES:
        raise ValidationError(f"未知模板分类: {body.category}")
    ruleset = RuleSet.model_validate(body.rule_config)
    t = Template(owner_id=user.id, name=body.name, category=body.category, description=body.description, current_version=1)
    db.add(t)
    db.flush()
    db.add(TemplateVersion(template_id=t.id, version=1, rule_config=ruleset.model_dump(exclude_none=True), confidence_report={"source": "用户手动创建"}))
    db.commit()
    return envelope(template_data(db, t), "模板已创建", rid(request))


@router.post("/parse")
async def parse(
    request: Request,
    file: UploadFile,
    name: str = Form(default=""),
    category: str = Form(default="undergraduate"),
    save: bool = Form(default=False),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = await file.read()
    filename = file.filename or "template.docx"
    storage.validate_upload(filename, data)
    if not filename.lower().endswith(".docx"):
        raise ValidationError("模板解析仅支持 DOCX 文件")
    result = parse_template(data, name or filename.rsplit(".", 1)[0])
    saved = None
    if save:
        if category not in CATEGORIES:
            raise ValidationError(f"未知模板分类: {category}")
        from app.api.v1.files import register_file

        f = register_file(db, user, None, filename, data, "originals", ".docx")
        t = Template(owner_id=user.id, name=name or filename.rsplit(".", 1)[0], category=category, description="由上传模板反向解析生成", current_version=1)
        db.add(t)
        db.flush()
        db.add(TemplateVersion(template_id=t.id, version=1, rule_config=result["rule_config"], source_file_id=f.id, confidence_report=result["confidence_report"]))
        db.commit()
        saved = template_data(db, t)
    return envelope({"parsed": result, "saved_template": saved}, "模板解析完成", rid(request))


@router.get("/{template_id}")
def get_template(template_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    t = db.get(Template, template_id)
    if not t:
        raise NotFoundError("模板不存在")
    if not t.is_builtin and t.owner_id != user.id:
        raise PermissionError_()
    tv = db.scalar(select(TemplateVersion).where(TemplateVersion.template_id == t.id, TemplateVersion.version == t.current_version))
    return envelope({"template": template_data(db, t), "rule_config": tv.rule_config if tv else {}, "confidence_report": tv.confidence_report if tv else {}}, request_id=rid(request))


@router.get("/{template_id}/rules")
def get_rules(template_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    t = db.get(Template, template_id)
    if not t:
        raise NotFoundError("模板不存在")
    if not t.is_builtin and t.owner_id != user.id:
        raise PermissionError_()
    tvs = db.scalars(select(TemplateVersion).where(TemplateVersion.template_id == t.id).order_by(TemplateVersion.version.desc())).all()
    current = next((v for v in tvs if v.version == t.current_version), None)
    return envelope({
        "current_version": t.current_version,
        "rule_config": current.rule_config if current else {},
        "versions": [{"version": v.version, "created_at": v.created_at.isoformat()} for v in tvs],
    }, request_id=rid(request))


@router.put("/{template_id}/rules")
def update_rules(template_id: str, body: RulesUpdate, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    t = db.get(Template, template_id)
    if not t:
        raise NotFoundError("模板不存在")
    _owned(t, user)
    ruleset = RuleSet.model_validate(body.rule_config)
    new_version = t.current_version + 1
    db.add(TemplateVersion(template_id=t.id, version=new_version, rule_config=ruleset.model_dump(exclude_none=True), confidence_report={"source": "用户编辑保存"}))
    t.current_version = new_version
    db.commit()
    return envelope({"template": template_data(db, t), "rule_config": ruleset.model_dump(exclude_none=True)}, f"已保存为版本 v{new_version}", rid(request))


@router.post("/{template_id}/copy")
def copy_template(template_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    t = db.get(Template, template_id)
    if not t:
        raise NotFoundError("模板不存在")
    if not t.is_builtin and t.owner_id != user.id:
        raise PermissionError_()
    tv = db.scalar(select(TemplateVersion).where(TemplateVersion.template_id == t.id, TemplateVersion.version == t.current_version))
    copy = Template(owner_id=user.id, name=f"{t.name}（副本）", category=t.category, description=t.description, current_version=1)
    db.add(copy)
    db.flush()
    db.add(TemplateVersion(template_id=copy.id, version=1, rule_config=tv.rule_config if tv else {}, confidence_report={"source": f"复制自 {t.name}"}))
    db.commit()
    return envelope(template_data(db, copy), "模板已复制", rid(request))


@router.delete("/{template_id}")
def delete_template(template_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    t = db.get(Template, template_id)
    if not t:
        raise NotFoundError("模板不存在")
    _owned(t, user)
    for tv in db.scalars(select(TemplateVersion).where(TemplateVersion.template_id == t.id)).all():
        db.delete(tv)
    db.delete(t)
    db.commit()
    return envelope(None, "模板已删除", rid(request))