"""Seed built-in templates and visual themes (idempotent)."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.engines.document.builtin_rules import BUILTIN_TEMPLATES
from app.engines.visual.themes import BUILTIN_THEMES
from app.models import Template, TemplateVersion, VisualTheme


def seed_builtin(db: Session):
    for spec in BUILTIN_TEMPLATES:
        exists = db.scalar(select(Template).where(Template.name == spec["name"], Template.is_builtin == True))  # noqa: E712
        if exists:
            continue
        t = Template(owner_id=None, name=spec["name"], category=spec["category"], description=spec["description"], is_builtin=True, current_version=1)
        db.add(t)
        db.flush()
        db.add(TemplateVersion(template_id=t.id, version=1, rule_config=spec["rule_config"], confidence_report={"source": "平台内置示例规范"}))
    for spec in BUILTIN_THEMES:
        exists = db.scalar(select(VisualTheme).where(VisualTheme.id == spec["id"]))
        if exists:
            continue
        db.add(VisualTheme(id=spec["id"], owner_id=None, name=spec["name"], theme_config=spec["config"], is_builtin=True))
    db.commit()