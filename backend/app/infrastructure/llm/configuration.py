"""Local-instance LLM configuration, shared by API and spawned workers.

Keys never appear in public responses. Atomic files avoid partial reads; the
original environment configuration remains the fallback until a UI save.
"""
import json
import os
import time
import uuid
from pathlib import Path
from threading import RLock
from urllib.parse import urlsplit, urlunsplit

import httpx
from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator, model_validator

from app.core.config import settings
from app.core.errors import AppError, ValidationError

_lock = RLock()


def normalize_base_url(value: str) -> str:
    value = value.strip().rstrip("/")
    if not value:
        return ""
    try:
        parsed = urlsplit(value)
        _ = parsed.port
    except ValueError:
        raise ValueError("接口地址格式无效") from None
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("接口地址必须为完整的 HTTP 或 HTTPS 地址")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("接口地址不能包含账号、密码、查询参数或片段；请将密钥填在API Key中")
    if any(char.isspace() or ord(char) < 32 for char in value) or "\\" in value:
        raise ValueError("接口地址含非法字符")
    if parsed.path.endswith("/chat/completions"):
        raise ValueError("请填写接口基础地址，不包含 /chat/completions")
    return urlunsplit((parsed.scheme, parsed.netloc, parsed.path, "", ""))


class LLMConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    provider: str = Field(default="openai_compatible", max_length=64)
    enabled: bool = True
    base_url: str = Field(default="", max_length=500)
    model: str = Field(default="", max_length=200)
    api_key: SecretStr = Field(default=SecretStr(""), max_length=4096)

    @field_validator("base_url")
    @classmethod
    def valid_url(cls, value):
        return normalize_base_url(value)

    @field_validator("model", "provider")
    @classmethod
    def trim_text(cls, value):
        if any(ord(char) < 32 for char in value):
            raise ValueError("模型和协议名称不能包含控制字符")
        return value.strip()

    @property
    def configured(self):
        return bool(self.enabled and self.base_url and self.model and self.api_key.get_secret_value())


class LLMConfigUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    provider: str = Field(default="openai_compatible", pattern="^openai_compatible$")
    enabled: bool = True
    base_url: str = Field(default="", max_length=500)
    model: str = Field(default="", max_length=200)
    api_key: SecretStr = Field(default=SecretStr(""), max_length=4096)
    clear_api_key: bool = False

    @model_validator(mode="after")
    def check(self):
        self.base_url = normalize_base_url(self.base_url)
        self.model = self.model.strip()
        if any(ord(char) < 32 for char in self.model):
            raise ValueError("模型名称不能包含控制字符")
        key = self.api_key.get_secret_value()
        if key != key.strip() or any(ord(char) < 32 for char in key):
            raise ValueError("密钥不能包含首尾空白或控制字符")
        if key and self.clear_api_key:
            raise ValueError("不能同时填写和清除密钥")
        return self


def config_path() -> Path:
    return settings.storage_path / "settings" / "llm.json"


def effective_config() -> tuple[LLMConfig, str]:
    path = config_path()
    try:
        if path.exists():
            return LLMConfig.model_validate(json.loads(path.read_text(encoding="utf-8"))), "local"
        return LLMConfig(provider=settings.llm_provider or "openai_compatible", base_url=settings.llm_base_url,
                         model=settings.llm_model, api_key=SecretStr(settings.llm_api_key)), "environment"
    except Exception:
        # Fail closed instead of unexpectedly falling back to an old credential.
        return LLMConfig(enabled=False), "unreadable"


def public_config(config: LLMConfig | None = None, source: str | None = None) -> dict:
    if config is None:
        config, source = effective_config()
    notice = "配置已启用。文本模型可用于论文分析与AI建议；图片模型需另行接入。"
    if source == "unreadable": notice = "无法读取本机模型配置，AI已停用，请重新填写并保存。"
    elif not config.enabled: notice = "AI已停用，已保存的配置保留，本地矢量与数据绘图继续可用。"
    elif not config.configured: notice = "模型未配置：请在设置页填写接口基础地址、模型名称和API Key。"
    return {"configured":config.configured, "enabled":config.enabled, "provider":config.provider,
            "base_url":config.base_url, "model":config.model, "has_api_key":bool(config.api_key.get_secret_value()),
            "source":source or "local", "notice":notice}


def candidate_config(update: LLMConfigUpdate) -> LLMConfig:
    previous,_ = effective_config()
    key = update.api_key.get_secret_value()
    if update.clear_api_key:
        key = ""
    elif not key:
        if update.base_url != previous.base_url and previous.api_key.get_secret_value():
            raise ValidationError("更换接口地址时请重新输入对应密钥，避免将原密钥发送到其他接口。")
        key = previous.api_key.get_secret_value()
    config = LLMConfig(provider=update.provider, enabled=update.enabled, base_url=update.base_url,
                       model=update.model, api_key=SecretStr(key))
    if config.enabled and not config.configured:
        raise ValidationError("启用AI前请填写接口基础地址、模型名称和API Key；清除密钥时请先停用AI。")
    return config


def save_config(update: LLMConfigUpdate) -> dict:
    with _lock:
        config = candidate_config(update)
        path = config_path()
        temporary = path.with_name("llm." + uuid.uuid4().hex + ".tmp")
        payload = {**config.model_dump(exclude={"api_key"}), "api_key":config.api_key.get_secret_value()}
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
                json.dump(payload, stream, ensure_ascii=False)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, path)
        except OSError as exc:
            raise AppError("无法保存模型配置，请检查服务端存储目录权限。", http_status=503) from exc
        finally:
            temporary.unlink(missing_ok=True)
    return public_config(config, "local")


def completion(config: LLMConfig, messages: list[dict], *, temperature=.2, max_tokens=1500, timeout=60) -> str:
    response = httpx.post(config.base_url + "/chat/completions",
                          headers={"Authorization":"Bearer " + config.api_key.get_secret_value()},
                          json={"model":config.model,"messages":messages,"temperature":temperature,"max_tokens":max_tokens},
                          timeout=timeout, follow_redirects=False, trust_env=False)
    response.raise_for_status()
    value = response.json()["choices"][0]["message"]["content"]
    if not isinstance(value, str) or not value.strip():
        raise ValueError("模型没有返回文本")
    return value


def test_config(update: LLMConfigUpdate) -> dict:
    config = candidate_config(update)
    if not config.configured:
        raise ValidationError("请先填写完整配置并打开启用开关，再测试连接。")
    started = time.monotonic()
    try:
        completion(config, [{"role":"user","content":"Reply with OK."}], temperature=0, max_tokens=8, timeout=20)
    except httpx.TimeoutException:
        raise AppError("连接超时，请检查接口地址或网络。", http_status=504) from None
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        message = {401:"密钥无效或已过期",403:"密钥或模型访问权限不足",404:"接口路径或模型不存在",429:"请求限流或额度不足"}.get(status, "服务商返回错误")
        raise AppError(f"连接测试失败：{message}（HTTP {status}）。", http_status=502) from None
    except Exception:
        raise AppError("连接失败或响应格式不兼容，请检查地址、网络及模型名称。", http_status=502) from None
    return {"ok":True,"latency_ms":round((time.monotonic()-started)*1000),"message":"连接成功，模型已返回有效文本。测试未修改保存的配置。"}
