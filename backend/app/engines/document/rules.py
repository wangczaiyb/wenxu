"""Unified format RuleSet with strict unit semantics (Pydantic 2)."""
from typing import Literal

from pydantic import BaseModel, Field, model_validator

Alignment = Literal["left", "center", "right", "justify"]
STYLE_TARGETS = (
    "title", "heading_1", "heading_2", "heading_3",
    "body", "figure_caption", "table_caption", "table", "references",
)


class FontRule(BaseModel):
    east_asia: str | None = Field(default=None, max_length=60)
    latin: str | None = Field(default=None, max_length=60)
    size_pt: float | None = Field(default=None, gt=0, le=200)
    bold: bool | None = None
    italic: bool | None = None
    color: str | None = Field(default=None, pattern=r"^#?[0-9a-fA-F]{6}$")
    char_spacing_pt: float | None = Field(default=None, ge=-10, le=50)


class ParagraphRule(BaseModel):
    alignment: Alignment | None = None
    # line spacing: exactly one of the two may be set
    line_spacing_multiple: float | None = Field(default=None, gt=0, le=10)
    line_spacing_pt: float | None = Field(default=None, gt=0, le=500)
    before_pt: float | None = Field(default=None, ge=0, le=500)
    after_pt: float | None = Field(default=None, ge=0, le=500)
    first_line_indent_chars: float | None = Field(default=None, ge=0, le=10)
    first_line_indent_pt: float | None = Field(default=None, ge=0, le=500)
    left_indent_pt: float | None = Field(default=None, ge=0, le=500)
    right_indent_pt: float | None = Field(default=None, ge=0, le=500)

    @model_validator(mode="after")
    def check_units(self):
        if self.line_spacing_multiple is not None and self.line_spacing_pt is not None:
            raise ValueError("行距只能设置倍数或固定值之一，不能同时设置")
        if self.first_line_indent_chars is not None and self.first_line_indent_pt is not None:
            raise ValueError("首行缩进只能设置字符数或磅值之一")
        return self


class StyleRule(BaseModel):
    font: FontRule = Field(default_factory=FontRule)
    paragraph: ParagraphRule = Field(default_factory=ParagraphRule)


class PageRule(BaseModel):
    size: Literal["A4", "A3", "Letter"] = "A4"
    orientation: Literal["portrait", "landscape"] = "portrait"
    margin_top_mm: float | None = Field(default=None, ge=0, le=100)
    margin_bottom_mm: float | None = Field(default=None, ge=0, le=100)
    margin_left_mm: float | None = Field(default=None, ge=0, le=100)
    margin_right_mm: float | None = Field(default=None, ge=0, le=100)


class RuleSet(BaseModel):
    schema_version: str = "1.0"
    name: str = Field(default="自定义规范", max_length=200)
    page: PageRule | None = None
    styles: dict[str, StyleRule] = Field(default_factory=dict)

    @model_validator(mode="after")
    def check_targets(self):
        for key in self.styles:
            if key not in STYLE_TARGETS:
                raise ValueError(f"未知的样式目标: {key}，允许: {', '.join(STYLE_TARGETS)}")
        return self


APPLY_SCOPES = ("all", "headings", "body", "captions", "tables", "references", "title")

SCOPE_TARGETS: dict[str, tuple[str, ...]] = {
    "all": STYLE_TARGETS,
    "headings": ("heading_1", "heading_2", "heading_3"),
    "body": ("body",),
    "captions": ("figure_caption", "table_caption"),
    "tables": ("table",),
    "references": ("references",),
    "title": ("title",),
}