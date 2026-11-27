import smtplib
import ssl
from email import policy
from email.message import EmailMessage
from email.utils import formatdate, make_msgid

from app.core.config import settings
from app.core.errors import AppError


def require_mail_configured() -> None:
    if not settings.mail_configured:
        raise AppError("邮件服务未配置", http_status=503)


def send_auth_code_email(email: str, purpose: str, code: str, ttl_seconds: int) -> None:
    require_mail_configured()
    action = "重置密码"
    minutes = max(1, ttl_seconds // 60)
    subject = f"文序 {action}验证码"
    body = (
        f"您正在申请{action}。\n\n"
        f"验证码：{code}\n"
        f"有效期：{minutes} 分钟。\n\n"
        "如果这不是您的操作，请忽略此邮件。请勿将验证码告知他人。"
    )
    send_text_email(email, subject, body)


def send_text_email(to_email: str, subject: str, body: str) -> None:
    """Send a real UTF-8 text email without logging credentials or message content."""
    require_mail_configured()
    message = EmailMessage(policy=policy.SMTP)
    message["From"] = settings.smtp_from_email
    message["To"] = to_email
    message["Subject"] = subject
    message["Date"] = formatdate(localtime=False)
    message["Message-ID"] = make_msgid(domain="wenxu.local")
    message.set_content(body)

    try:
        if settings.smtp_port == 465:
            smtp = smtplib.SMTP_SSL(
                settings.smtp_host,
                settings.smtp_port,
                timeout=settings.smtp_timeout_seconds,
                context=ssl.create_default_context(),
            )
        else:
            smtp = smtplib.SMTP(
                settings.smtp_host,
                settings.smtp_port,
                timeout=settings.smtp_timeout_seconds,
            )
        with smtp:
            if settings.smtp_use_tls and settings.smtp_port != 465:
                smtp.starttls(context=ssl.create_default_context())
            if settings.smtp_username:
                smtp.login(settings.smtp_username, settings.smtp_password)
            smtp.send_message(message)
    except (OSError, smtplib.SMTPException, ssl.SSLError, UnicodeError):
        raise AppError("邮件发送失败，请稍后重试", http_status=502) from None
