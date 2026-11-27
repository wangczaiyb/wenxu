"""Research illustration planning; persistence reuses the versioned Diagram model."""
import io

from fastapi import APIRouter, Depends, File as Upload, Request, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.v1.diagrams import diagram_data, _owned
from app.core.errors import ValidationError
from app.core.response import envelope, rid
from app.engines.visual.figure_studio import build_figure, catalog
from app.infrastructure.database.session import get_db
from app.infrastructure.storage.local import validate_upload
from app.models import Diagram, User
from app.schemas.figure import FigureBrief
from app.schemas.graph import GraphSpec

router = APIRouter(prefix="/figures", tags=["research figures"])


@router.get("/catalog")
def figure_catalog(request: Request, user: User = Depends(get_current_user)):
    return envelope(catalog(), request_id=rid(request))


@router.post("/plan")
def plan(body: FigureBrief, request: Request, user: User = Depends(get_current_user)):
    return envelope(build_figure(body), request_id=rid(request))


@router.post("/extract")
async def extract(request: Request, file: UploadFile = Upload(...), user: User = Depends(get_current_user)):
    data = await file.read(5 * 1024 * 1024 + 1)
    if len(data) > 5 * 1024 * 1024:
        raise ValidationError("论文文本导入上限为5MB；较大论文请粘贴摘要和方法部分。")
    name = file.filename or ""
    try:
        if name.lower().endswith(".txt"):
            text = data.decode("utf-8-sig")
        elif name.lower().endswith(".docx"):
            validate_upload(name, data)
            from docx import Document
            doc = Document(io.BytesIO(data))
            text = "\n".join([p.text for p in doc.paragraphs] + [" | ".join(cell.text for cell in row.cells) for table in doc.tables for row in table.rows])
        else:
            raise ValidationError("本地导入支持 UTF-8 TXT 和 DOCX。PDF 请先提取文字后粘贴；不将未解析内容冒充论文分析。")
    except ValidationError:
        raise
    except Exception as exc:
        raise ValidationError("无法读取论文文本，请检查编码或 DOCX 文件完整性。") from exc
    if not text.strip():
        raise ValidationError("未提取到文字，请使用包含正文的文件。")
    return envelope({"text": text[:24000], "truncated": len(text) > 24000, "filename": name}, request_id=rid(request))


class FigureOutput(BaseModel):
    width_mm: float = Field(default=180, ge=40, le=300, allow_inf_nan=False)
    aspect: float = Field(default=16 / 9, ge=0.4, le=3, allow_inf_nan=False)
    dpi: int = Field(default=300, ge=72, le=600)


class FigureSave(BaseModel):
    brief: FigureBrief
    prompt: str = Field(default="", max_length=20000)
    output: FigureOutput = Field(default_factory=FigureOutput)
    diagram_id: str | None = Field(default=None, min_length=1, max_length=64)
    graph_data: GraphSpec | None = None


@router.post("")
def save(body: FigureSave, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    # Save only a validated graph. Regenerate when no scene was supplied; browser
    # SVG and model-authored executable rendering code are never accepted.
    brief = body.brief.model_copy(update={"use_llm": False})
    result = build_figure(brief)
    if body.graph_data is not None:
        result["graph_data"] = body.graph_data.graph_data()
    if body.prompt.strip(): result["prompt"] = body.prompt
    result["output"] = body.output.model_dump()
    graph = result["graph_data"]
    graph["figure_studio"] = {key: value for key,value in result.items() if key != "graph_data"}
    if body.diagram_id:
        diagram = _owned(db, body.diagram_id, user)
        if not diagram.graph_data.get("figure_studio"):
            raise ValidationError("该图不是论文配图方案，请另存为新的论文配图。")
        diagram.name, diagram.graph_data = brief.title, graph
    else:
        diagram = Diagram(owner_id=user.id, name=brief.title, graph_data=graph)
        db.add(diagram)
    db.commit()
    return envelope(diagram_data(diagram), "论文配图已保存，可在流程图编辑器继续编辑", rid(request))
