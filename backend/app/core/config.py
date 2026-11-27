from pathlib import Path

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(PROJECT_ROOT / ".env", BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    app_name: str = "文序"
    demo_mode: bool = False
    demo_username: str = "demo2026"
    database_url: str = f"sqlite:///{(PROJECT_ROOT / 'doculab.db').as_posix()}"
    storage_backend: str = "local"
    storage_root: str = str(PROJECT_ROOT / "storage")
    llm_provider: str = ""
    llm_api_key: str = ""
    llm_base_url: str = ""
    llm_model: str = ""
    max_upload_size_mb: int = 20
    secret_key: str = "dev-insecure-secret-change-me"
    access_token_expire_minutes: int = 60
    session_expire_minutes: int = 10080

    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from_email: str = ""
    smtp_use_tls: bool = True
    smtp_timeout_seconds: int = 15
    auth_code_ttl_seconds: int = Field(default=600, gt=0)
    auth_code_resend_seconds: int = Field(default=60, ge=0)
    auth_code_max_attempts: int = Field(default=5, gt=0)
    auth_rate_limit_window_seconds: int = Field(default=900, gt=0)
    auth_rate_limit_max: int = Field(default=10, gt=0)

    worker_in_process: bool = True
    chart_render_timeout_seconds: int = 120
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    @field_validator(
        "session_expire_minutes", "smtp_port", "smtp_timeout_seconds", "access_token_expire_minutes"
    )
    @classmethod
    def positive_numbers(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("must be positive")
        return value

    @model_validator(mode="after")
    def validate_demo_mode(self):
        if self.demo_mode and self.app_env != "development":
            raise ValueError("DEMO_MODE is only allowed when APP_ENV=development")
        return self

    @property
    def mail_configured(self) -> bool:
        """Expose readiness only; never expose SMTP credentials."""
        return bool(self.smtp_host.strip() and self.smtp_from_email.strip())

    @property
    def storage_path(self) -> Path:
        p = Path(self.storage_root)
        if not p.is_absolute():
            p = PROJECT_ROOT / p
        return p

    @property
    def database_url_effective(self) -> str:
        """Resolve relative SQLite URLs against the project root so the same DB
        is used regardless of the process working directory."""
        url = self.database_url
        prefix = "sqlite:///"
        if url.startswith(prefix) and not url.startswith("sqlite:////"):
            raw = url[len(prefix):]
            if raw and raw != ":memory:" and not Path(raw).is_absolute():
                return prefix + (PROJECT_ROOT / raw).as_posix()
        return url

    @property
    def llm_configured(self) -> bool:
        from app.infrastructure.llm.configuration import effective_config
        return effective_config()[0].configured


settings = Settings()
