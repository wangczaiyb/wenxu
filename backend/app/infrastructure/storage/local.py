import hashlib
import io
import re
import zipfile
import os
import uuid
from pathlib import Path

from app.core.config import settings
from app.core.errors import ValidationError

ALLOWED_UPLOAD_EXT = {".docx", ".csv", ".xlsx"}
SUBDIRS = ("originals", "processed", "charts", "exports", "temp")
MAX_UNCOMPRESSED_RATIO = 200
MAX_UNCOMPRESSED_BYTES = 500 * 1024 * 1024

MIME_BY_EXT = {
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".csv": "text/csv",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".json": "application/json",
    ".pdf": "application/pdf",
    ".tiff": "image/tiff",
}


def ensure_dirs() -> None:
    for sub in SUBDIRS:
        (settings.storage_path / sub).mkdir(parents=True, exist_ok=True)


def safe_ext(filename: str) -> str:
    return Path(filename).suffix.lower()


def validate_upload(filename: str, data: bytes) -> str:
    ext = safe_ext(filename)
    if ext not in ALLOWED_UPLOAD_EXT:
        raise ValidationError(f"不支持的文件类型 {ext or '(无扩展名)'}，仅支持 DOCX / CSV / XLSX")
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if len(data) > max_bytes:
        raise ValidationError(f"文件超过 {settings.max_upload_size_mb}MB 限制")
    if not data:
        raise ValidationError("文件内容为空")
    if ext in (".docx", ".xlsx"):
        if not zipfile.is_zipfile(io.BytesIO(data)):
            raise ValidationError("文件不是有效的 OOXML 包（伪装或损坏的文件）")
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            total = sum(i.file_size for i in zf.infolist())
            if total > MAX_UNCOMPRESSED_BYTES or (len(data) > 0 and total / len(data) > MAX_UNCOMPRESSED_RATIO):
                raise ValidationError("文件解压后过大，疑似压缩炸弹，已拒绝")
            for name in zf.namelist():
                if ".." in name or name.startswith("/") or "\\" in name:
                    raise ValidationError("文件包内含非法路径，已拒绝")
            if ext == ".docx" and "word/document.xml" not in zf.namelist():
                raise ValidationError("DOCX 缺少 word/document.xml，不是有效文档")
            if ext == ".xlsx" and "xl/workbook.xml" not in zf.namelist():
                raise ValidationError("XLSX 缺少 xl/workbook.xml，不是有效工作簿")
    if ext == ".csv":
        try:
            data.decode("utf-8")
        except UnicodeDecodeError:
            try:
                data.decode("gbk")
            except UnicodeDecodeError:
                raise ValidationError("CSV 编码无法识别（支持 UTF-8 / GBK）")
    return ext


def save_bytes(subdir: str, data: bytes, ext: str, file_id: str) -> str:
    if subdir not in SUBDIRS:
        raise ValidationError("非法存储目录")
    if not re.fullmatch(r"\.[a-z0-9]{1,8}", ext):
        raise ValidationError("非法扩展名")
    ensure_dirs()
    key = f"{subdir}/{file_id}{ext}"
    from app.infrastructure.storage.batch import record_output
    record_output(key)
    path = settings.storage_path / key
    temporary = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    try:
        with temporary.open("xb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
    return key


def resolve_key(storage_key: str) -> Path:
    if ".." in storage_key or storage_key.startswith(("/", "\\")):
        raise ValidationError("非法存储路径")
    root = settings.storage_path.resolve()
    path = (root / storage_key).resolve()
    if not str(path).startswith(str(root)):
        raise ValidationError("非法存储路径")
    if not path.is_file():
        raise ValidationError("文件不存在或已被清理")
    return path


def read_bytes(storage_key: str) -> bytes:
    return resolve_key(storage_key).read_bytes()


def sha256_of(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def delete_key(storage_key: str) -> None:
    try:
        resolve_key(storage_key).unlink()
    except Exception:
        pass
