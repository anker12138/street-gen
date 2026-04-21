"""客户端通用：异常类型 + 重试装饰器 + 共享 OpenAI 客户端."""

from __future__ import annotations

from functools import lru_cache

from openai import APIConnectionError, APIError, APITimeoutError, OpenAI, RateLimitError
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from street_gen.config import get_settings
from street_gen.utils.rate_limit import RateLimiter


class LLMError(Exception):
    """模型调用层错误（重试已耗尽 / 不可恢复）."""


class LLMParseError(LLMError):
    """LLM 返回内容解析失败."""


_RETRYABLE = (APIConnectionError, APITimeoutError, RateLimitError, APIError)


def with_retry(func):
    """对外暴露的 tenacity 重试装饰器，使用全局配置."""
    settings = get_settings()
    return retry(
        reraise=True,
        stop=stop_after_attempt(settings.qwen_max_retries),
        wait=wait_exponential(
            multiplier=settings.qwen_retry_backoff_seconds, min=1, max=30
        ),
        retry=retry_if_exception_type(_RETRYABLE),
    )(func)


@lru_cache(maxsize=1)
def get_openai_client() -> OpenAI:
    settings = get_settings()
    return OpenAI(
        api_key=settings.qwen_api_key,
        base_url=settings.qwen_base_url,
        timeout=settings.qwen_timeout_seconds,
        max_retries=0,  # 重试由 tenacity 控制
    )


@lru_cache(maxsize=1)
def get_rate_limiter() -> RateLimiter:
    return RateLimiter(get_settings().qwen_min_interval_seconds)
