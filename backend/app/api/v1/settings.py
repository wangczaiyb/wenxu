"""Authenticated, local-instance configuration. Responses never include keys."""
import ipaddress
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, Request

from app.api.deps import get_current_user
from app.core.errors import PermissionError_
from app.core.config import settings
from app.core.response import envelope, rid
from app.infrastructure.llm.configuration import LLMConfigUpdate, public_config, save_config, test_config
from app.models import User

router = APIRouter(prefix="/settings", tags=["settings"])


def local_operator(request: Request, user: User = Depends(get_current_user)):
    if settings.app_env == "production":
        raise PermissionError_("云端模型配置由管理员通过服务器环境变量设置。")
    try:
        local = ipaddress.ip_address(request.client.host).is_loopback
    except (ValueError, AttributeError):
        local = False
    if not local:
        raise PermissionError_("本机实例模型配置仅允许从本机访问；请在运行文序的电脑上打开设置。")
    origin = request.headers.get("origin")
    if origin:
        try:
            parsed = urlsplit(origin)
            allowed = {value.strip().rstrip("/") for value in settings.cors_origins.split(",")}
            if parsed.hostname not in ("localhost", "127.0.0.1", "::1") or origin.rstrip("/") not in allowed:
                raise ValueError()
        except ValueError:
            raise PermissionError_("配置操作来源不匹配，请从文序设置页面操作。") from None
    return user


@router.get("/llm")
def get_config(request: Request, user: User = Depends(local_operator)):
    return envelope(public_config(), request_id=rid(request))


@router.put("/llm")
def update_config(body: LLMConfigUpdate, request: Request, user: User = Depends(local_operator)):
    return envelope(save_config(body), "模型配置已保存并立即生效", rid(request))


@router.post("/llm/test")
def test_connection(body: LLMConfigUpdate, request: Request, user: User = Depends(local_operator)):
    return envelope(test_config(body), request_id=rid(request))
