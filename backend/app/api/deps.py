import secrets
from datetime import datetime, timezone

from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import NotFoundError, PermissionError_, UnauthorizedError
from app.core.security import decode_access_token, hash_password, hash_token
from app.infrastructure.database.session import get_db
from app.models import AuthSession, File, Project, User

COOKIE_NAME = "doculab_token"


def get_request_token(request: Request) -> str | None:
    token = request.cookies.get(COOKIE_NAME)
    if token:
        return token
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer ") and auth[7:]:
        return auth[7:]
    return None


def _demo_user(db: Session) -> User:
    user = db.scalar(select(User).where(User.username == settings.demo_username))
    if user:
        if user.is_disabled:
            raise UnauthorizedError("账号已被禁用")
        return user
    user = User(
        username=settings.demo_username,
        email=f"{settings.demo_username}@doculab.local",
        password_hash=hash_password(secrets.token_hex(24)),
        email_verified=True,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        user = db.scalar(select(User).where(User.username == settings.demo_username))
    return user


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = get_request_token(request)
    if token:
        payload = decode_access_token(token)
        if payload:
            session = db.scalar(
                select(AuthSession)
                .where(AuthSession.id == payload["sid"], AuthSession.token_hash == hash_token(token))
                .limit(1)
            )
            now = datetime.now(timezone.utc)
            expires_at = session.expires_at if session else None
            if expires_at is not None and expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=timezone.utc)
            if (
                session
                and session.revoked_at is None
                and expires_at is not None
                and expires_at > now
            ):
                user = db.get(User, payload["sub"])
                if user and user.id == session.user_id and not user.is_disabled:
                    return user
        raise UnauthorizedError("登录已过期，请重新登录")
    if settings.demo_mode and settings.app_env == "development":
        return _demo_user(db)
    raise UnauthorizedError()


def get_owned_project(db: Session, project_id: str, user: User) -> Project:
    project = db.get(Project, project_id)
    if not project:
        raise NotFoundError("项目不存在")
    if project.user_id != user.id:
        raise PermissionError_()
    return project


def get_owned_file(db: Session, file_id: str, user: User) -> File:
    f = db.get(File, file_id)
    if not f:
        raise NotFoundError("文件不存在")
    if f.owner_id != user.id:
        raise PermissionError_()
    return f