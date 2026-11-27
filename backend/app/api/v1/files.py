import urllib.parse

from fastapi import APIRouter, Depends, Form, Request, UploadFile
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_owned_file, get_owned_project
from app.api.v1.projects import file_data
from app.core.errors import AppError, ValidationError
from app.core.response import envelope, rid
from app.infrastructure.database.session import get_db
from app.infrastructure.storage import local as storage
from app.models import File, User

router = APIRouter(prefix="/files", tags=["files"])


def register_file(db: Session, user: User, project_id: str | None, original_name: str, data: bytes, subdir: str, ext: str, source_file_id: str | None = None, *, commit: bool = True) -> File:
    f = File(
        project_id=project_id,
        owner_id=user.id,
        original_name=original_name,
        storage_key="",
        mime_type=storage.MIME_BY_EXT.get(ext, "application/octet-stream"),
        file_size=len(data),
        sha256=storage.sha256_of(data),
        source_file_id=source_file_id,
    )
    db.add(f)
    db.flush()
    f.storage_key = storage.save_bytes(subdir, data, ext, f.id)
    if commit:
        db.commit()
    else:
        db.flush()
    return f


@router.post("/upload")
async def upload(
    request: Request,
    file: UploadFile,
    project_id: str | None = Form(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if project_id:
        get_owned_project(db, project_id, user)
    data = await file.read()
    name = file.filename or "unnamed"
    ext = storage.validate_upload(name, data)
    f = register_file(db, user, project_id, name, data, "originals", ext)
    return envelope(file_data(f), "上传成功", rid(request))


@router.get("")
def list_files(request: Request, project_id: str = "", user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = select(File).where(File.owner_id == user.id)
    if project_id:
        stmt = stmt.where(File.project_id == project_id)
    files = db.scalars(stmt.order_by(File.created_at.desc()).limit(200)).all()
    return envelope([file_data(f) for f in files], request_id=rid(request))


@router.get("/{file_id}")
def get_file(file_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return envelope(file_data(get_owned_file(db, file_id, user)), request_id=rid(request))


@router.get("/{file_id}/download")
def download(file_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    f = get_owned_file(db, file_id, user)
    data = storage.read_bytes(f.storage_key)
    quoted = urllib.parse.quote(f.original_name)
    return Response(
        content=data,
        media_type=f.mime_type or "application/octet-stream",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quoted}"},
    )


@router.delete("/{file_id}")
def delete_file(file_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    f = get_owned_file(db, file_id, user)
    from app.models import ChartSpec, DocumentAnalysis, DocumentVersion

    if db.scalar(select(ChartSpec).where(ChartSpec.source_file_id == f.id)):
        raise AppError("该文件被图表引用，请先删除相关图表")
    configs = db.scalars(select(ChartSpec.chart_config).where(ChartSpec.owner_id == user.id)).all()
    if any(panel.get("source_file_id") == f.id for config in configs
           for panel in (config or {}).get("panels", []) if isinstance(panel, dict)):
        raise AppError("该文件被图表子图引用，请先更换子图数据源或删除相关图表")
    if db.scalar(select(DocumentVersion).where((DocumentVersion.source_file_id == f.id) | (DocumentVersion.output_file_id == f.id))):
        raise AppError("该文件存在文档版本记录，不能直接删除")
    db.delete(f)
    db.commit()
    storage.delete_key(f.storage_key)
    return envelope(None, "文件已删除", rid(request))
