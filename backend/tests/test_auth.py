import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError

from app.api.deps import COOKIE_NAME
from app.core.config import settings
from app.core.security import decode_access_token, hash_password
from app.infrastructure.database.session import SessionLocal
from app.main import app
from app.models import AuthRateLimit, AuthSession, EmailVerificationCode, User
from app.services import mail
from tests.conftest import ok


@pytest.fixture(autouse=True)
def isolate_auth_tables():
    db = SessionLocal()
    db.execute(delete(AuthRateLimit))
    db.execute(delete(EmailVerificationCode))
    db.execute(delete(AuthSession))
    db.commit()
    db.close()
    yield
    db = SessionLocal()
    db.execute(delete(AuthRateLimit))
    db.execute(delete(EmailVerificationCode))
    db.execute(delete(AuthSession))
    db.commit()
    db.close()


@pytest.fixture()
def fake_mail(monkeypatch):
    messages = []
    monkeypatch.setattr(settings, "smtp_host", "smtp.test.local")
    monkeypatch.setattr(settings, "smtp_from_email", "noreply@test.local")

    def capture(to_email, subject, body):
        messages.append({"to": to_email, "subject": subject, "body": body})

    monkeypatch.setattr(mail, "send_text_email", capture)
    return messages


def request_code(client, fake_mail, email):
    r = client.post("/api/v1/auth/send-code", json={"email": email, "purpose": "reset"})
    assert r.status_code == 200, r.text
    assert r.json()["data"] is None
    match = re.search(r"\b(\d{6})\b", fake_mail[-1]["body"])
    assert match, "verification code missing from fake email body"
    return match.group(1)


def register_payload(email, password="secret123"):
    return {"email": email, "password": password}


def test_register_without_smtp_creates_real_session_and_allows_login(client, monkeypatch):
    monkeypatch.setattr(settings, "smtp_host", "")
    monkeypatch.setattr(settings, "smtp_from_email", "")
    email = "Auth.User@Test.COM"
    r = client.post("/api/v1/auth/register", json=register_payload(f"  {email}  "))
    assert r.status_code == 200, r.text
    data = r.json()["data"]
    assert data["user"]["email"] == "auth.user@test.com"
    assert data["user"]["email_verified"] is False
    assert set(data["user"]) == {"id", "username", "email", "email_verified", "created_at"}
    assert "token" not in data and "password" not in data["user"]
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie and "path=/" in cookie
    assert "secure" not in cookie
    token = client.cookies.get(COOKIE_NAME)
    payload = decode_access_token(token)
    assert payload and payload["sid"]
    assert ok(client.get("/api/v1/auth/me"))["email"] == "auth.user@test.com"

    ok(client.post("/api/v1/auth/logout"))
    r = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401
    assert COOKIE_NAME not in client.cookies
    r = client.post("/api/v1/auth/login", json={"email": email.upper(), "password": "secret123"})
    assert r.status_code == 200, r.text
    assert "token" not in r.json()["data"]


def test_registration_rejects_removed_code_and_username_fields(client):
    r = client.post(
        "/api/v1/auth/register",
        json={"email": "old-client@test.com", "code": "123456", "username": "old_client", "password": "secret123"},
    )
    assert r.status_code == 422
    assert not client.cookies.get(COOKIE_NAME)


def test_send_code_no_longer_accepts_registration_purpose(client, fake_mail):
    r = client.post("/api/v1/auth/send-code", json={"email": "old-client@test.com", "purpose": "register"})
    assert r.status_code == 422
    assert fake_mail == []


def test_email_normalization_generated_username_and_duplicate_registration(client):
    email = "Case.User+Tag@Test.COM"
    r = client.post("/api/v1/auth/register", json=register_payload(f" {email} "))
    assert r.status_code == 200, r.text
    user = r.json()["data"]["user"]
    assert user["email"] == "case.user+tag@test.com"
    assert user["username"]

    db = SessionLocal()
    original = db.get(User, user["id"])
    duplicate = User(
        username="case_duplicate",
        email=user["email"].upper(),
        password_hash=original.password_hash,
        email_verified=True,
    )
    db.add(duplicate)
    with pytest.raises(IntegrityError):
        db.flush()
    db.rollback()
    assert db.scalar(select(User.id).where(User.id == user["id"])) == user["id"]
    db.close()

    r = client.post("/api/v1/auth/register", json=register_payload(user["email"].upper()))
    assert r.status_code == 400
    assert r.json()["message"] == "邮箱已被注册"


def test_concurrent_registration_keeps_database_uniqueness():
    email = "concurrent@test.com"

    def register_once():
        with TestClient(app) as c:
            return c.post("/api/v1/auth/register", json=register_payload(email))

    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(lambda _: register_once(), range(2)))
    assert sorted(response.status_code for response in responses) == [200, 400]
    db = SessionLocal()
    assert db.scalar(select(func.count()).select_from(User).where(User.email == email)) == 1
    db.close()


def test_login_accepts_email_only_and_preserves_legacy_verified_account(client):
    db = SessionLocal()
    legacy = User(
        username="Legacy_User",
        email="legacy@test.com",
        password_hash=hash_password("secret123"),
        email_verified=True,
        is_disabled=False,
    )
    db.add(legacy)
    db.commit()
    db.close()

    r = client.post("/api/v1/auth/login", json={"email": " LEGACY@TEST.COM ", "password": "secret123"})
    assert r.status_code == 200, r.text
    assert r.json()["data"]["user"]["email_verified"] is True
    client.post("/api/v1/auth/logout")
    r = client.post("/api/v1/auth/login", json={"username": "legacy_user", "password": "secret123"})
    assert r.status_code == 422
    r = client.post("/api/v1/auth/login", json={"email": "missing@test.com", "password": "wrong"})
    assert r.status_code == 401
    assert r.json()["message"] == "邮箱或密码错误"


def test_disabled_account_cannot_login_or_use_existing_session(client):
    email = "disabled@test.com"
    r = client.post("/api/v1/auth/register", json=register_payload(email))
    assert r.status_code == 200, r.text
    token = client.cookies.get(COOKIE_NAME)
    db = SessionLocal()
    user = db.scalar(select(User).where(User.email == email))
    db.execute(update(User).where(User.id == user.id).values(is_disabled=True))
    db.commit()
    db.close()

    r = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401
    r = client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})
    assert r.status_code == 401
    assert r.json()["message"] == "邮箱或密码错误"


def test_wrong_code_attempt_limit(client, fake_mail):
    email = "attempts@test.com"
    client.post("/api/v1/auth/register", json=register_payload(email))
    code = request_code(client, fake_mail, email)
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(settings.auth_code_max_attempts):
        r = client.post(
            "/api/v1/auth/reset-password",
            json={"email": email, "code": wrong, "password": "newsecret123"},
        )
        assert r.status_code == 400, r.text
    r = client.post(
        "/api/v1/auth/reset-password",
        json={"email": email, "code": code, "password": "newsecret123"},
    )
    assert r.status_code == 400
    db = SessionLocal()
    row = db.scalar(select(EmailVerificationCode).where(EmailVerificationCode.email == email))
    assert row.attempts == settings.auth_code_max_attempts
    assert row.consumed_at is not None
    db.close()


def test_expired_code_rejected(client, fake_mail):
    email = "expired@test.com"
    client.post("/api/v1/auth/register", json=register_payload(email))
    request_code(client, fake_mail, email)
    db = SessionLocal()
    row = db.scalar(select(EmailVerificationCode).where(EmailVerificationCode.email == email))
    row.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    db.commit()
    db.close()
    r = client.post(
        "/api/v1/auth/reset-password",
        json={"email": email, "code": "123456", "password": "newsecret123"},
    )
    assert r.status_code == 400


def test_code_is_one_time_and_resend_invalidates_old_code(client, fake_mail, monkeypatch):
    email = "onetime@test.com"
    client.post("/api/v1/auth/register", json=register_payload(email))
    old_code = request_code(client, fake_mail, email)
    monkeypatch.setattr(settings, "auth_code_resend_seconds", 0)
    new_code = request_code(client, fake_mail, email)
    assert old_code != new_code
    r = client.post(
        "/api/v1/auth/reset-password",
        json={"email": email, "code": old_code, "password": "newsecret123"},
    )
    assert r.status_code == 400
    r = client.post(
        "/api/v1/auth/reset-password",
        json={"email": email, "code": new_code, "password": "newsecret123"},
    )
    assert r.status_code == 200, r.text
    r = client.post(
        "/api/v1/auth/reset-password",
        json={"email": email, "code": new_code, "password": "anothersecret"},
    )
    assert r.status_code == 400


def test_password_reset_revokes_all_sessions_and_allows_new_login(client, fake_mail):
    email = "reset@test.com"
    client.post("/api/v1/auth/register", json=register_payload(email))
    first_token = client.cookies.get(COOKIE_NAME)
    r = client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})
    second_token = client.cookies.get(COOKIE_NAME)
    reset_code = request_code(client, fake_mail, email)
    r = client.post(
        "/api/v1/auth/reset-password",
        json={"email": email.upper(), "code": reset_code, "password": "newsecret123"},
    )
    assert r.status_code == 200, r.text
    assert r.json()["data"] is None
    for token in (first_token, second_token):
        r = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 401
    r = client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})
    assert r.status_code == 401
    r = client.post("/api/v1/auth/login", json={"email": email, "password": "newsecret123"})
    assert r.status_code == 200, r.text
    db = SessionLocal()
    user = db.scalar(select(User).where(User.email == email))
    assert user.email_verified is True and user.password_hash.startswith("$argon2")
    assert "newsecret123" not in user.password_hash
    db.close()


def test_mail_not_configured_blocks_only_password_recovery(client, monkeypatch):
    monkeypatch.setattr(settings, "smtp_host", "")
    monkeypatch.setattr(settings, "smtp_from_email", "")
    email = "unconfigured@test.com"
    r = client.post("/api/v1/auth/register", json=register_payload(email))
    assert r.status_code == 200, r.text
    client.post("/api/v1/auth/logout")
    r = client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})
    assert r.status_code == 200, r.text
    for path, payload in (
        ("send-code", {"email": email, "purpose": "reset"}),
        ("reset-password", {"email": email, "code": "123456", "password": "newsecret123"}),
    ):
        r = client.post(f"/api/v1/auth/{path}", json=payload)
        assert r.status_code == 503
        assert r.json()["message"] == "邮件服务未配置"
    r = client.post("/api/v1/auth/reset-password", json={"email": email, "password": "newsecret123"})
    assert r.status_code == 422


def test_send_code_resend_interval_and_ip_identity_limits(client, fake_mail, monkeypatch):
    monkeypatch.setattr(settings, "auth_rate_limit_max", 2)
    request_code(client, fake_mail, "resend@test.com")
    r = client.post("/api/v1/auth/send-code", json={"email": "resend@test.com", "purpose": "reset"})
    assert r.status_code == 429

    db = SessionLocal()
    db.execute(delete(AuthRateLimit))
    db.commit()
    db.close()
    monkeypatch.setattr(settings, "auth_code_resend_seconds", 0)
    request_code(client, fake_mail, "identity@test.com")
    request_code(client, fake_mail, "identity@test.com")
    r = client.post("/api/v1/auth/send-code", json={"email": "identity@test.com", "purpose": "reset"})
    assert r.status_code == 429

    db = SessionLocal()
    db.execute(delete(AuthRateLimit))
    db.commit()
    db.close()
    request_code(client, fake_mail, "ip-one@test.com")
    request_code(client, fake_mail, "ip-two@test.com")
    r = client.post("/api/v1/auth/send-code", json={"email": "ip-three@test.com", "purpose": "reset"})
    assert r.status_code == 429


def test_login_rate_limit_counts_failures_without_enumeration(client, monkeypatch):
    email = "ratelogin@test.com"
    client.post("/api/v1/auth/register", json=register_payload(email))
    client.post("/api/v1/auth/logout")
    monkeypatch.setattr(settings, "auth_rate_limit_max", 1)
    r = client.post("/api/v1/auth/login", json={"email": email, "password": "wrong-password"})
    assert r.status_code == 401
    r = client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})
    assert r.status_code == 429
    r = client.post("/api/v1/auth/login", json={"email": "other-login@test.com", "password": "wrong-password"})
    assert r.status_code == 429


def test_register_and_reset_actions_are_limited(client, fake_mail, monkeypatch):
    monkeypatch.setattr(settings, "auth_rate_limit_max", 1)
    email = "actionlimit@test.com"
    r = client.post("/api/v1/auth/register", json=register_payload(email))
    assert r.status_code == 200, r.text
    r = client.post("/api/v1/auth/register", json=register_payload("second@test.com"))
    assert r.status_code == 429

    db = SessionLocal()
    db.execute(delete(AuthRateLimit))
    db.commit()
    db.close()
    code = request_code(client, fake_mail, email)
    wrong = "000000" if code != "000000" else "111111"
    r = client.post(
        "/api/v1/auth/reset-password",
        json={"email": email, "code": wrong, "password": "newsecret123"},
    )
    assert r.status_code == 400
    r = client.post(
        "/api/v1/auth/reset-password",
        json={"email": email, "code": code, "password": "newsecret123"},
    )
    assert r.status_code == 429


def test_password_code_and_full_token_are_not_stored_plaintext(client, fake_mail, caplog):
    email = "storage@test.com"
    client.post("/api/v1/auth/register", json=register_payload(email))
    token = client.cookies.get(COOKIE_NAME)
    code = request_code(client, fake_mail, email)
    db = SessionLocal()
    user = db.scalar(select(User).where(User.email == email))
    code_row = db.scalar(select(EmailVerificationCode).where(EmailVerificationCode.email == email))
    session = db.scalar(select(AuthSession).where(AuthSession.user_id == user.id))
    assert user.password_hash.startswith("$argon2") and "secret123" not in user.password_hash
    assert code_row.code_hash != code and code not in code_row.code_hash
    assert session.token_hash != token and token not in session.token_hash
    stored_values = " ".join(str(value) for value in code_row.__dict__.values())
    assert code not in stored_values
    db.close()
    assert code not in caplog.text
    assert "secret123" not in caplog.text
    assert token not in caplog.text


def test_expired_server_session_rejected_even_with_valid_jwt(client):
    email = "sessionexpiry@test.com"
    client.post("/api/v1/auth/register", json=register_payload(email))
    token = client.cookies.get(COOKIE_NAME)
    payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
    db = SessionLocal()
    db.execute(
        update(AuthSession)
        .where(AuthSession.id == payload["sid"])
        .values(expires_at=datetime.now(timezone.utc) - timedelta(seconds=1))
    )
    db.commit()
    db.close()
    r = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401


def test_demo_mode_never_bypasses_authentication_in_production(client, monkeypatch):
    monkeypatch.setattr(settings, "demo_mode", True)
    monkeypatch.setattr(settings, "app_env", "development")
    assert client.get("/api/v1/auth/me").status_code == 200
    client.post("/api/v1/auth/logout")
    monkeypatch.setattr(settings, "app_env", "production")
    assert client.get("/api/v1/projects").status_code == 401


def test_unauthenticated_me_returns_null_without_error(client):
    r = client.get("/api/v1/auth/me")
    assert r.status_code == 200
    assert r.json()["data"] is None


def test_unauthorized_access_and_invalid_token(client):
    assert client.get("/api/v1/projects").status_code == 401
    r = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer invalid.token.here"})
    assert r.status_code == 401


def test_registration_validation(client):
    r = client.post("/api/v1/auth/register", json={"email": "bad", "password": "123"})
    assert r.status_code == 422


def test_health_exposes_wenxu_brand_and_only_mail_readiness(client, fake_mail):
    health = client.get("/health").json()
    assert health["app"] == "文序"
    assert health["mail_configured"] is True
    assert "smtp_password" not in health and "secret_key" not in health
