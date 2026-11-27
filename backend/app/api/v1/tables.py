import math

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_owned_file
from app.core.errors import ValidationError
from app.core.response import envelope, rid
from app.engines.data.profile import list_sheets, load_dataframe
from app.engines.document.parser import parse_document
from app.engines.table.three_line import ThreeLineConfig
from app.infrastructure.database.session import get_db
from app.infrastructure.storage import local as storage
from app.models import User
from app.services.jobs import create_job, job_data

router = APIRouter(prefix="/tables", tags=["tables"])


def _cell_text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        return ""
    text = str(value)
    return "" if text in ("nan", "NaN", "<NA>", "NaT", "None") else text


class ParseRequest(BaseModel):
    file_id: str
    sheet: str | None = None


@router.post("/parse")
def parse_tables(body: ParseRequest, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    f = get_owned_file(db, body.file_id, user)
    ext = "." + f.original_name.rsplit(".", 1)[-1].lower()
    raw = storage.read_bytes(f.storage_key)
    if ext == ".docx":
        parsed = parse_document(raw)
        tables = [e for e in parsed["structure"]["elements"] if e["element_type"] == "table"]
        return envelope({"source_type": "docx", "tables": tables}, f"识别到 {len(tables)} 个表格", rid(request))
    if ext == ".xlsx":
        sheets = list_sheets(raw)
        if body.sheet and body.sheet not in sheets:
            raise ValidationError(f"Sheet 不存在: {body.sheet}")
        active = body.sheet or sheets[0]
        df = load_dataframe(raw, ext, active)
        rows = [[_cell_text(c) for c in df.columns]] + [
            [_cell_text(v) for v in row] for row in df.head(60).values.tolist()
        ]
        tables = [{
            "element_id": "sheet0",
            "table_index": 0,
            "sheet": active,
            "row_count": int(df.shape[0]) + 1,
            "col_count": int(df.shape[1]),
            "rows_preview": rows,
            "text": f"工作表 {active}",
        }]
        return envelope({"source_type": "xlsx", "sheets": sheets, "tables": tables}, "工作表已解析为表格", rid(request))
    raise ValidationError("表格识别仅支持 DOCX / XLSX")


class ConvertRequest(BaseModel):
    file_id: str
    table_index: int = 0
    sheet: str | None = None
    config: dict = {}


@router.post("/three-line")
def three_line(body: ConvertRequest, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    f = get_owned_file(db, body.file_id, user)
    cfg = ThreeLineConfig.model_validate(body.config)
    job = create_job(db, user, "table_convert", {
        "file_id": f.id,
        "table_index": body.table_index,
        "sheet": body.sheet,
        "config": cfg.model_dump(),
    }, project_id=f.project_id)
    return envelope({"job": job_data(job)}, "三线表转换任务已创建", rid(request))


class ExportRequest(BaseModel):
    output_file_id: str


@router.post("/export")
def export_table(body: ExportRequest, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    f = get_owned_file(db, body.output_file_id, user)
    return envelope({"file_id": f.id, "file_name": f.original_name, "download_url": f"/api/v1/files/{f.id}/download"}, "导出文件已就绪", rid(request))