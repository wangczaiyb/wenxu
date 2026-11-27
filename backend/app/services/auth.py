import re
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import Request
from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert as postgresql_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppError
from app.core.security import (
    auth_codes_equal,
    create_access_token,
    decode_access_token,
    generate_auth_code,
    hash_auth_code,
    hash_password,
    hash_token,
    new_session_id,
)
from app.models import AuthRateLimit, AuthSession, EmailVerificationCode, User, utcnow


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def request_ip(request: Request) -> str:
    # Do not trust spoofable X-Forwarded-For headers.
    return request.client.host if request.client else "unknown"


def check_auth_rate_limit(db: Session, request: Request, action: str, identity: str) -> None:
    now = utcnow()
    window = settings.auth_rate_limit_window_seconds
    start = datetime.fromtimestamp((int(now.timestamp()) // window) * window, tz=timezone.utc)
    dialect = db.get_bind().dialect.name
    if dialect == "sqlite":
        insert_statement = sqlite_insert
    elif dialect == "postgresql":
        insert_statement = postgresql_insert
    else:
        raise RuntimeError("unsupported database dialect for atomic authentication rate limiting")

    for kind, value in (("ip", request_ip(request)), ("identity", identity.strip().lower())):
        key_identity = f"{kind}:{value}"[:320]
        statement = insert_statement(AuthRateLimit).values(
            action=action,
            identity=key_identity,
            window_start=start,
            count=1,
        )
        statement = statement.on_conflict_do_update(
            index_elements=["action", "identity", "window_start"],
            set_={"count": AuthRateLimit.count + 1},
        )
        count = db.execute(statement.returning(AuthRateLimit.count)).scalar_one()
        db.commit()
        if count > settings.auth_rate_limit_max:
            raise AppError("操作过于频繁，请稍后再试", http_status=429)


def consume_email_code(db: Session, email: str, purpose: str, code: str) -> None:
    now = utcnow()
    row = db.scalar(
        select(EmailVerificationCode)
        .where(EmailVerificationCode.email == email, EmailVerificationCode.purpose == purpose)
        .order_by(EmailVerificationCode.created_at.desc(), EmailVerificationCode.id.desc())
        .limit(1)
    )
    invalid = AppError("验证码错误、已过期或已使用")
    if not row or row.consumed_at is not None or _utc(row.expires_at) <= now:
        db.commit()
        raise invalid
    if row.attempts >= settings.auth_code_max_attempts:
        db.commit()
        raise invalid

    expected_hash = hash_auth_code(code)
    if auth_codes_equal(row.code_hash, expected_hash):
        statement = (
            update(EmailVerificationCode)
            .where(
                EmailVerificationCode.id == row.id,
                EmailVerificationCode.consumed_at.is_(None),
                EmailVerificationCode.expires_at > now,
                EmailVerificationCode.attempts < settings.auth_code_max_attempts,
                EmailVerificationCode.code_hash == expected_hash,
            )
            .values(consumed_at=now)
            .execution_options(synchronize_session=False)
        )
        consumed = db.execute(statement.returning(EmailVerificationCode.id)).scalar_one_or_none()
        db.commit()
        if consumed is None:
            raise invalid
        return

    statement = (
        update(EmailVerificationCode)
        .where(
            EmailVerificationCode.id == row.id,
            EmailVerificationCode.consumed_at.is_(None),
            EmailVerificationCode.expires_at > now,
            EmailVerificationCode.attempts < settings.auth_code_max_attempts,
        )
        .values(attempts=EmailVerificationCode.attempts + 1)
        .execution_options(synchronize_session=False)
    )
    attempts = db.execute(statement.returning(EmailVerificationCode.attempts)).scalar_one_or_none()
    if attempts is not None and attempts >= settings.auth_code_max_attempts:
        db.execute(
            update(EmailVerificationCode)
            .where(EmailVerificationCode.id == row.id)
            .values(consumed_at=now)
        )
    db.commit()
    raise invalid


def issue_email_code(db: Session, email: str, purpose: str) -> None:
    from app.services import mail

    now = utcnow()
    latest = db.scalar(
        select(EmailVerificationCode)
        .where(EmailVerificationCode.email == email, EmailVerificationCode.purpose == purpose)
        .order_by(EmailVerificationCode.created_at.desc(), EmailVerificationCode.id.desc())
        .limit(1)
    )
    if latest and (now - _utc(latest.last_sent_at)).total_seconds() < settings.auth_code_resend_seconds:
        raise AppError("验证码发送过于频繁，请稍后再试", http_status=429)

    db.execute(
        update(EmailVerificationCode)
        .where(
            EmailVerificationCode.email == email,
            EmailVerificationCode.purpose == purpose,
            EmailVerificationCode.consumed_at.is_(None),
        )
        .values(consumed_at=now)
        .execution_options(synchronize_session=False)
    )
    code = generate_auth_code()
    row = EmailVerificationCode(
        email=email,
        purpose=purpose,
        code_hash=hash_auth_code(code),
        expires_at=now + timedelta(seconds=settings.auth_code_ttl_seconds),
        attempts=0,
        consumed_at=None,
        last_sent_at=now,
        created_at=now,
    )
    db.add(row)
    db.commit()
    try:
        mail.send_auth_code_email(email, purpose, code, settings.auth_code_ttl_seconds)
    except AppError:
        # Never leave an undelivered code usable.
        row.consumed_at = utcnow()
        db.commit()
        raise


def create_user_session(db: Session, user: User) -> tuple[str, str]:
    sid = new_session_id()
    token = create_access_token(user.id, sid)
    db.add(
        AuthSession(
            id=sid,
            user_id=user.id,
            token_hash=hash_token(token),
            expires_at=utcnow() + timedelta(minutes=settings.session_expire_minutes),
            revoked_at=None,
            created_at=utcnow(),
        )
    )
    db.flush()
    return sid, token


def revoke_current_session(db: Session, token: str | None) -> None:
    if not token:
        return
    payload = decode_access_token(token)
    if not payload:
        return
    db.execute(
        update(AuthSession)
        .where(
            AuthSession.id == payload["sid"],
            AuthSession.token_hash == hash_token(token),
            AuthSession.revoked_at.is_(None),
        )
        .values(revoked_at=utcnow())
    )
    db.commit()


def revoke_all_user_sessions(db: Session, user_id: str) -> None:
    db.execute(
        update(AuthSession)
        .where(AuthSession.user_id == user_id, AuthSession.revoked_at.is_(None))
        .values(revoked_at=utcnow())
    )


def find_user_for_login(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(func.lower(User.email) == email).limit(1))


def generate_username(db: Session, email: str) -> str:
    local = email.split("@", 1)[0]
    base = re.sub(r"[^\w\u4e00-\u9fff-]", "_", local).strip("_")[:64] or "user"
    if len(base) == 1:
        base += "_"
    candidate = base
    while db.scalar(select(User.id).where(User.username == candidate).limit(1)):
        suffix = secrets.token_hex(3)
        candidate = f"{base[: 64 - len(suffix) - 1]}_{suffix}"
    return candidate


def register_user(db: Session, email: str, password: str) -> User:
    username = generate_username(db, email)
    if db.scalar(select(User.id).where(func.lower(User.email) == email).limit(1)):
        raise AppError("邮箱已被注册")
    user = User(
        username=username,
        email=email,
        password_hash=hash_password(password),
        email_verified=False,
        is_disabled=False,
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        if db.scalar(select(User.id).where(func.lower(User.email) == email).limit(1)):
            raise AppError("邮箱已被注册") from None
        if db.scalar(select(User.id).where(User.username == username).limit(1)):
            raise AppError("用户名已被注册") from None
        raise exc
    return user


def reset_user_password(db: Session, email: str, code: str, password: str) -> None:
    consume_email_code(db, email, "reset", code)
    user = db.scalar(select(User).where(func.lower(User.email) == email).limit(1))
    if not user:
        raise AppError("重置请求无效，请重新获取验证码")
    user.password_hash = hash_password(password)
    user.email_verified = True
    revoke_all_user_sessions(db, user.id)
    db.commit()
