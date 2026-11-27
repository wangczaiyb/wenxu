import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

_EMAIL_LOCAL_RE = re.compile(r"^[A-Za-z0-9!#$%&'*+/=?^_`{|}~.-]+$")
_DOMAIN_LABEL_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?$")


def normalize_email(value: str) -> str:
    email = value.strip().lower()
    if len(email) > 255 or email.count("@") != 1 or any(ch.isspace() for ch in email):
        raise ValueError("邮箱格式不正确")
    local, domain = email.rsplit("@", 1)
    if (
        not local
        or len(local) > 64
        or local.startswith(".")
        or local.endswith(".")
        or ".." in local
        or not _EMAIL_LOCAL_RE.fullmatch(local)
        or "." not in domain
        or len(domain) > 253
    ):
        raise ValueError("邮箱格式不正确")
    labels = domain.split(".")
    if any(not _DOMAIN_LABEL_RE.fullmatch(label) for label in labels):
        raise ValueError("邮箱格式不正确")
    return email



class SendCodeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(max_length=255)
    purpose: Literal["reset"]

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email_field(cls, value):
        return normalize_email(value) if isinstance(value, str) else value


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(max_length=255)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email_field(cls, value):
        return normalize_email(value) if isinstance(value, str) else value


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(max_length=255)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email_field(cls, value):
        return normalize_email(value) if isinstance(value, str) else value


class ResetPasswordRequest(BaseModel):
    email: str = Field(max_length=255)
    code: str = Field(pattern=r"^\d{6}$")
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email_field(cls, value):
        return normalize_email(value) if isinstance(value, str) else value


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    project_type: str = Field(default="thesis", max_length=50)
    description: str = Field(default="", max_length=2000)


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    project_type: str | None = Field(default=None, max_length=50)
    description: str | None = Field(default=None, max_length=2000)
    status: str | None = Field(default=None, pattern=r"^(active|archived)$")