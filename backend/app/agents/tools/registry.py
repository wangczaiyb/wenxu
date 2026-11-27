"""Registered agent tools with Pydantic parameter schemas. Only registered tools can run."""
from pydantic import BaseModel, Field


class DocumentInspectParams(BaseModel):
    file_id: str


class TemplateExtractParams(BaseModel):
    file_id: str
    name: str = ""
    category: str = "undergraduate"


class FormatDiffParams(BaseModel):
    file_id: str
    template_id: str | None = None
    ruleset: dict | None = None
    scope: str = "all"


class FormatApplyParams(BaseModel):
    file_id: str
    template_id: str | None = None
    ruleset: dict | None = None
    scope: str = "all"


class ChartGenerateParams(BaseModel):
    source_file_id: str
    spec: dict


class TableConvertParams(BaseModel):
    file_id: str
    table_index: int = 0
    sheet: str | None = None
    config: dict = Field(default_factory=dict)


class DataProfileParams(BaseModel):
    file_id: str
    sheet: str | None = None


class AuditRunParams(BaseModel):
    file_id: str


class ExportDocumentParams(BaseModel):
    file_id: str


TOOL_REGISTRY: dict[str, dict] = {
    "document.inspect": {"schema": DocumentInspectParams, "description": "解析 DOCX 文档结构与样式", "kind": "sync"},
    "template.extract": {"schema": TemplateExtractParams, "description": "反向解析模板 DOCX 提取格式规范", "kind": "sync"},
    "format.diff": {"schema": FormatDiffParams, "description": "计算文档与目标规范的格式差异", "kind": "sync"},
    "format.apply": {"schema": FormatApplyParams, "description": "按规范精准修改文档格式并生成新版本", "kind": "job", "job_type": "format_apply"},
    "chart.generate": {"schema": ChartGenerateParams, "description": "用真实数据生成科研图表（SVG/PNG）", "kind": "job", "job_type": "chart_generate"},
    "table.convert": {"schema": TableConvertParams, "description": "将表格转换为学术三线表并导出 DOCX", "kind": "job", "job_type": "table_convert"},
    "data.profile": {"schema": DataProfileParams, "description": "数据预览、类型识别、缺失值与描述性统计", "kind": "sync"},
    "audit.run": {"schema": AuditRunParams, "description": "执行标点/编号/引用/格式确定性检查", "kind": "job", "job_type": "audit_run"},
    "export.document": {"schema": ExportDocumentParams, "description": "生成文件下载入口", "kind": "sync"},
}


def validate_tool_params(tool: str, params: dict) -> BaseModel:
    if tool not in TOOL_REGISTRY:
        raise ValueError(f"未注册的工具: {tool}")
    return TOOL_REGISTRY[tool]["schema"].model_validate(params)