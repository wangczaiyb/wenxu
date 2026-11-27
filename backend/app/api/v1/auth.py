from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.api.deps import COOKIE_NAME, get_current_user, get_request_token
from app.core.config import settings
from app.core.errors import UnauthorizedError
from app.core.response import envelope, rid
from app.core.security import verify_password
from app.infrastructure.database.session import get_db
from app.models import User
from app.schemas.common import LoginRequest, RegisterRequest, ResetPasswordRequest, SendCodeRequest
from app.services import auth as auth_service, mail

router = APIRouter(prefix="/auth", tags=["auth"])


def user_data(u: User) -> dict:
    return {
        "id": u.id,
        "username": u.username,
        "email": u.email,
        "email_verified": u.email_verified,
        "created_at": u.created_at.isoformat(),
    }


def _set_auth_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=settings.session_expire_minutes * 60,
        httponly=True,
        samesite="lax",
        secure=settings.app_env == "production",
        path="/",
    )


@router.post("/send-code")
def send_code(body: SendCodeRequest, request: Request, db: Session = Depends(get_db)):
    mail.require_mail_configured()
    auth_service.check_auth_rate_limit(db, request, "send-code", f"email:{body.email}")
    auth_service.issue_email_code(db, body.email, body.purpose)
    return envelope(None, "如果该邮箱可以接收邮件，验证码已发送", rid(request))


@router.post("/register")
def register(body: RegisterRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    auth_service.check_auth_rate_limit(db, request, "register", f"email:{body.email}")
    user = auth_service.register_user(db, body.email, body.password)
    _, token = auth_service.create_user_session(db, user)
    db.commit()
    _set_auth_cookie(response, token)
    return envelope({"user": user_data(user)}, "注册成功", rid(request))


@router.post("/login")
def login(body: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    auth_service.check_auth_rate_limit(db, request, "login", f"email:{body.email}")
    user = auth_service.find_user_for_login(db, body.email)
    if not user or not verify_password(body.password, user.password_hash) or user.is_disabled:
        raise UnauthorizedError("邮箱或密码错误")
    _, token = auth_service.create_user_session(db, user)
    db.commit()
    _set_auth_cookie(response, token)
    return envelope({"user": user_data(user)}, "登录成功", rid(request))


@router.post("/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    auth_service.revoke_current_session(db, get_request_token(request))
    response.delete_cookie(COOKIE_NAME, path="/")
    return envelope(None, "已退出登录", rid(request))


@router.get("/me")
def me(request: Request, db: Session = Depends(get_db)):
    if get_request_token(request) is None and not (settings.demo_mode and settings.app_env == "development"):
        return envelope(None, request_id=rid(request))
    user = get_current_user(request, db)
    return envelope(user_data(user), request_id=rid(request))


@router.post("/reset-password")
def reset_password(body: ResetPasswordRequest, request: Request, db: Session = Depends(get_db)):
    mail.require_mail_configured()
    auth_service.check_auth_rate_limit(db, request, "reset-password", f"email:{body.email}")
    auth_service.reset_user_password(db, body.email, body.code, body.password)
    return envelope(None, "密码已重置，请使用新密码登录", rid(request))
