from fastapi import APIRouter, Depends, Request
from fastapi.responses import Response
from pydantic import BaseModel, Field
from pydantic import ValidationError as PydanticValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_owned_file, get_owned_project
from app.core.errors import NotFoundError, PermissionError_, ValidationError
from app.core.response import envelope, rid
from app.engines.data.profile import list_sheets, load_dataframe, profile_dataframe
from app.engines.visual.generator import CHART_TYPES, ChartSpecModel
from app.engines.visual.themes import BUILTIN_THEMES
from app.infrastructure.database.session import get_db
from app.infrastructure.storage import local as storage
from app.models import ChartSpec, File, User, VisualTheme, Job
from app.services.jobs import create_job, job_data
from app.schemas.visual_theme import validate_theme_config

router = APIRouter(prefix="/charts", tags=["charts"])


def _validate_spec(raw: dict) -> ChartSpecModel:
    try:
        return ChartSpecModel.model_validate(raw)
    except PydanticValidationError as e:
        first = e.errors()[0]
        loc = ".".join(str(x) for x in first.get("loc", []))
        raise ValidationError(f"图表参数校验失败: {loc} {first.get('msg', '')}".strip())


def _validate_sources(db, user, source: File, spec: ChartSpecModel):
    sources = [(source, spec.source_sheet)]
    for panel in spec.panels if spec.chart_type == "multi" else []:
        panel_file = get_owned_file(db, panel.source_file_id, user) if panel.source_file_id else source
        # Explicit source with no sheet selects its own first sheet; null source inherits.
        sheet = panel.source_sheet if panel.source_sheet is not None else (None if panel.source_file_id else spec.source_sheet)
        sources.append((panel_file, sheet))
    sheets_by_id = {}
    for file, sheet in sources:
        ext = "." + file.original_name.rsplit(".", 1)[-1].lower()
        if ext not in (".csv", ".xlsx"):
            raise ValidationError("图表数据源仅支持 CSV / XLSX")
        if sheet and ext == ".xlsx":
            if file.id not in sheets_by_id:
                sheets_by_id[file.id] = list_sheets(storage.read_bytes(file.storage_key))
            if sheet not in sheets_by_id[file.id]:
                raise ValidationError(f"Sheet 不存在: {file.original_name} / {sheet}")


def _render_results(db: Session, charts: list[ChartSpec]) -> dict:
    if not charts:
        return {}
    ids = [c.id for c in charts]
    jobs = db.scalars(select(Job).where(
        Job.user_id == charts[0].owner_id, Job.job_type == "chart_generate",
        Job.status == "SUCCEEDED", Job.result_data["chart_id"].as_string().in_(ids),
    ).order_by(Job.completed_at.desc(), Job.id.desc())).all()
    results = {}
    for job in jobs:
        chart_id = (job.result_data or {}).get("chart_id")
        results.setdefault(chart_id, job.result_data)
    return results


def chart_data(c: ChartSpec, result: dict | None = None) -> dict:
    return {
        "id": c.id,
        "project_id": c.project_id,
        "source_file_id": c.source_file_id,
        "chart_name": c.chart_name,
        "chart_type": c.chart_type,
        "chart_config": c.chart_config,
        "theme_id": c.theme_id,
        "svg_file_id": c.svg_file_id,
        "png_file_id": c.png_file_id,
        "pdf_file_id": c.pdf_file_id,
        "tiff_file_id": c.tiff_file_id,
        "render_warnings": (result or {}).get("warnings", []),
        "render_metadata": (result or {}).get("render_metadata", {}),
        "created_at": c.created_at.isoformat(),
        "updated_at": c.updated_at.isoformat(),
    }


def _owned_chart(db, chart_id, user) -> ChartSpec:
    c = db.get(ChartSpec, chart_id)
    if not c:
        raise NotFoundError("图表不存在")
    if c.owner_id != user.id:
        raise PermissionError_()
    return c


class ProfileRequest(BaseModel):
    file_id: str
    sheet: str | None = None


@router.post("/data/profile")
def data_profile(body: ProfileRequest, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    f = get_owned_file(db, body.file_id, user)
    ext = "." + f.original_name.rsplit(".", 1)[-1].lower()
    if ext not in (".csv", ".xlsx"):
        raise ValidationError("数据分析仅支持 CSV / XLSX")
    raw = storage.read_bytes(f.storage_key)
    sheets = list_sheets(raw) if ext == ".xlsx" else None
    if body.sheet and sheets and body.sheet not in sheets:
        raise ValidationError(f"Sheet 不存在: {body.sheet}")
    df = load_dataframe(raw, ext, body.sheet)
    result = profile_dataframe(df, sheets, body.sheet or (sheets[0] if sheets else None))
    result["file_id"] = f.id
    result["file_name"] = f.original_name
    return envelope(result, "数据解析完成", rid(request))


class GenerateRequest(BaseModel):
    source_file_id: str
    spec: dict
    chart_id: str | None = None
    project_id: str | None = None


@router.post("/generate")
def generate(body: GenerateRequest, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    f = get_owned_file(db, body.source_file_id, user)
    spec = _validate_spec(body.spec)
    _validate_sources(db, user, f, spec)
    if body.chart_id:
        _owned_chart(db, body.chart_id, user)
    if body.project_id:
        get_owned_project(db, body.project_id, user)
    job = create_job(db, user, "chart_generate", {
        "source_file_id": f.id,
        "spec": spec.model_dump(),
        "chart_id": body.chart_id,
    }, project_id=body.project_id or f.project_id)
    return envelope({"job": job_data(job)}, "图表生成任务已创建", rid(request))


@router.get("")
def list_charts(request: Request, project_id: str = "", user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = select(ChartSpec).where(ChartSpec.owner_id == user.id)
    if project_id:
        stmt = stmt.where(ChartSpec.project_id == project_id)
    charts = db.scalars(stmt.order_by(ChartSpec.updated_at.desc())).all()
    results = _render_results(db, charts)
    return envelope([chart_data(c, results.get(c.id)) for c in charts], request_id=rid(request))


@router.get("/themes")
def list_themes(request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    custom = db.scalars(select(VisualTheme).where(VisualTheme.owner_id == user.id)).all()
    out = [{"id": t["id"], "name": t["name"], "config": t["config"], "is_builtin": True} for t in BUILTIN_THEMES]
    out += [{"id": t.id, "name": t.name, "config": t.theme_config, "is_builtin": False} for t in custom]
    return envelope(out, request_id=rid(request))


class ThemeCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    config: dict


@router.post("/themes")
def create_theme(body: ThemeCreate, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    base = dict(BUILTIN_THEMES[0]["config"])
    try:
        base.update(validate_theme_config(body.config))
    except ValueError as exc:
        raise ValidationError(str(exc))
    t = VisualTheme(owner_id=user.id, name=body.name, theme_config=base)
    db.add(t)
    db.commit()
    return envelope({"id": t.id, "name": t.name, "config": t.theme_config, "is_builtin": False}, "主题已保存", rid(request))


@router.delete("/themes/{theme_id}")
def delete_theme(theme_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    t = db.get(VisualTheme, theme_id)
    if not t:
        raise NotFoundError("主题不存在")
    if t.is_builtin or t.owner_id != user.id:
        raise PermissionError_("内置主题不可删除")
    db.delete(t)
    db.commit()
    return envelope(None, "主题已删除", rid(request))


@router.get("/{chart_id}")
def get_chart(chart_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    chart = _owned_chart(db, chart_id, user)
    return envelope(chart_data(chart, _render_results(db, [chart]).get(chart.id)), request_id=rid(request))


@router.get("/{chart_id}/preview")
def preview(chart_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    c = _owned_chart(db, chart_id, user)
    if not c.png_file_id:
        raise NotFoundError("图表尚未生成")
    f = get_owned_file(db, c.png_file_id, user)
    return Response(content=storage.read_bytes(f.storage_key), media_type="image/png", headers={"Cache-Control": "no-store"})


class ChartUpdate(BaseModel):
    spec: dict
    source_file_id: str | None = None


@router.put("/{chart_id}")
def update_chart(chart_id: str, body: ChartUpdate, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    c = _owned_chart(db, chart_id, user)
    source = get_owned_file(db, body.source_file_id or c.source_file_id, user)
    spec = _validate_spec(body.spec)
    _validate_sources(db, user, source, spec)
    job = create_job(db, user, "chart_generate", {
        "source_file_id": source.id,
        "spec": spec.model_dump(),
        "chart_id": c.id,
    }, project_id=c.project_id)
    return envelope({"job": job_data(job)}, "图表重新生成任务已创建", rid(request))


class ExportRequest(BaseModel):
    format: str = Field(default="png", pattern=r"^(svg|png|pdf|tiff)$")


@router.post("/{chart_id}/export")
def export_chart(chart_id: str, body: ExportRequest, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    c = _owned_chart(db, chart_id, user)
    file_id = {
        "svg": c.svg_file_id,
        "png": c.png_file_id,
        "pdf": c.pdf_file_id,
        "tiff": c.tiff_file_id,
    }.get(body.format)
    if not file_id:
        raise NotFoundError("请先生成图表")
    f = get_owned_file(db, file_id, user)
    return envelope({"file_id": f.id, "file_name": f.original_name, "download_url": f"/api/v1/files/{f.id}/download"}, "导出文件已就绪", rid(request))


@router.delete("/{chart_id}")
def delete_chart(chart_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    c = _owned_chart(db, chart_id, user)
    for fid in (c.svg_file_id, c.png_file_id, c.pdf_file_id, c.tiff_file_id):
        if fid:
            f = db.get(File, fid)
            if f:
                storage.delete_key(f.storage_key)
                db.delete(f)
    db.delete(c)
    db.commit()
    return envelope(None, "图表已删除", rid(request))
