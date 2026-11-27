import urllib.parse

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_owned_project
from app.schemas.graph import GraphSpec
from app.core.errors import AppError, NotFoundError, PermissionError_, ValidationError
from app.engines.visual.diagram_pdf import render_diagram_pdf
from app.core.response import envelope, rid
from app.infrastructure.database.session import get_db
from app.models import Diagram, User

router = APIRouter(prefix="/diagrams", tags=["diagrams"])


def diagram_data(d: Diagram) -> dict:
    return {
        "id": d.id,
        "project_id": d.project_id,
        "name": d.name,
        "graph_data": d.graph_data,
        "created_at": d.created_at.isoformat(),
        "updated_at": d.updated_at.isoformat(),
    }


def _owned(db, diagram_id, user) -> Diagram:
    d = db.get(Diagram, diagram_id)
    if not d:
        raise NotFoundError("流程图不存在")
    if d.owner_id != user.id:
        raise PermissionError_()
    return d


class DiagramSave(BaseModel):
    name: str = Field(default="未命名流程图", max_length=200)
    graph_data: dict
    project_id: str | None = None

    @model_validator(mode="after")
    def validate_graph(self):
        self.graph_data = GraphSpec.model_validate(self.graph_data).graph_data()
        return self


@router.get("")
def list_diagrams(request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ds = db.scalars(select(Diagram).where(Diagram.owner_id == user.id).order_by(Diagram.updated_at.desc())).all()
    return envelope([diagram_data(d) for d in ds], request_id=rid(request))


@router.post("")
def create_diagram(body: DiagramSave, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if body.project_id:
        get_owned_project(db, body.project_id, user)
    d = Diagram(owner_id=user.id, name=body.name, graph_data=body.graph_data, project_id=body.project_id)
    db.add(d)
    db.commit()
    return envelope(diagram_data(d), "流程图已保存", rid(request))


@router.get("/{diagram_id}")
def get_diagram(diagram_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return envelope(diagram_data(_owned(db, diagram_id, user)), request_id=rid(request))


@router.put("/{diagram_id}")
def update_diagram(diagram_id: str, body: DiagramSave, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    d = _owned(db, diagram_id, user)
    d.name = body.name
    d.graph_data = body.graph_data
    db.commit()
    return envelope(diagram_data(d), "流程图已更新", rid(request))


@router.delete("/{diagram_id}")
def delete_diagram(diagram_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    d = _owned(db, diagram_id, user)
    db.delete(d)
    db.commit()
    return envelope(None, "流程图已删除", rid(request))

class DiagramExportRequest(BaseModel):
    name: str = Field(default="diagram", max_length=200)
    theme: str = "academic"
    nodes: list[dict] = Field(default_factory=list)
    edges: list[dict] = Field(default_factory=list)
    page_width_mm: float | None = Field(default=None, ge=40, le=500, allow_inf_nan=False)
    page_aspect: float = Field(default=16 / 9, ge=0.4, le=3, allow_inf_nan=False)

    @model_validator(mode="after")
    def validate_graph(self):
        graph = GraphSpec.model_validate({"theme": self.theme, "nodes": self.nodes, "edges": self.edges})
        canonical = graph.graph_data()
        self.nodes, self.edges = canonical["nodes"], canonical["edges"]
        return self


@router.post("/export")
def export_diagram_pdf(
    body: DiagramExportRequest,
    request: Request,
    user: User = Depends(get_current_user),
):
    if not body.nodes:
        raise ValidationError("流程图没有节点，无法导出")
    if len(body.nodes) > 200 or len(body.edges) > 400:
        raise ValidationError("图形规模超出导出上限")
    try:
        page_size = (body.page_width_mm, body.page_width_mm / body.page_aspect) if body.page_width_mm else None
        pdf = render_diagram_pdf(body.theme, body.nodes, body.edges, page_size_mm=page_size)
    except ValueError as exc:
        raise AppError(str(exc))
    filename = urllib.parse.quote(f"{body.name or 'diagram'}.pdf")
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{filename}"},
    )
