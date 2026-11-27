import uuid

from fastapi import Request


def envelope(data=None, message: str = "操作成功", request_id: str | None = None):
    return {
        "success": True,
        "code": 0,
        "message": message,
        "data": data,
        "request_id": request_id or f"req_{uuid.uuid4().hex[:12]}",
    }


def error_envelope(message: str, code: int, request_id: str | None = None):
    return {
        "success": False,
        "code": code,
        "message": message,
        "data": None,
        "request_id": request_id or f"req_{uuid.uuid4().hex[:12]}",
    }


def rid(request: Request) -> str:
    return getattr(request.state, "request_id", f"req_{uuid.uuid4().hex[:12]}")