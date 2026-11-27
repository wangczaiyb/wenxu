"""OpenAI-compatible LLM adapter. Key stays server-side; absent key => disabled."""
import httpx

from app.core.config import settings
from app.infrastructure.llm.configuration import completion, effective_config, public_config


class LLMNotConfigured(Exception):
    pass


def llm_status() -> dict:
    return public_config()


def chat(messages: list[dict], temperature: float = 0.2, max_tokens: int = 1500) -> str:
    config, _ = effective_config()
    if not config.configured:
        raise LLMNotConfigured("LLM 未配置")
    return completion(config, messages, temperature=temperature, max_tokens=max_tokens)
