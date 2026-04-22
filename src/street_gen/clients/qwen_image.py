"""Qwen 文生图客户端：自动路由两套后端.

- wan* 系列模型 → DashScope 原生 ImageSynthesis（任务轮询）
- qwen-image* 系列模型 → DashScope MultiModalConversation（同步，仅支持此接口）
- 其他模型 → OpenAI 兼容 /images/generations

图像 QPS 远低于文本，使用独立限速器（QWEN_IMAGE_MIN_INTERVAL_SECONDS）和
独立重试装饰器（捕获 DashScope InvalidTask 和 OpenAI APIError 429）。
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import dashscope
from dashscope import ImageSynthesis, MultiModalConversation
from dashscope.common.error import InvalidTask as DSInvalidTask
from openai import APIError as OAIAPIError
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from street_gen.clients.base import LLMError, get_openai_client
from street_gen.config import get_settings
from street_gen.utils.io import download_image
from street_gen.utils.rate_limit import RateLimiter


@lru_cache(maxsize=1)
def _get_image_rate_limiter() -> RateLimiter:
    """图像专用限速器，默认 3 秒/次，可通过 QWEN_IMAGE_MIN_INTERVAL_SECONDS 覆盖."""
    return RateLimiter(get_settings().qwen_image_min_interval_seconds)


def _image_retry(func):
    """图像专用 tenacity 装饰器：捕获 DashScope InvalidTask 和 OpenAI 5xx/429."""
    settings = get_settings()
    return retry(
        reraise=True,
        stop=stop_after_attempt(settings.qwen_image_max_retries),
        wait=wait_exponential(
            multiplier=settings.qwen_retry_backoff_seconds, min=5, max=60
        ),
        retry=retry_if_exception_type((LLMError, DSInvalidTask, OAIAPIError)),
    )(func)


def _ensure_api_key() -> None:
    settings = get_settings()
    if not dashscope.api_key:
        dashscope.api_key = settings.qwen_api_key


def _extract_url(item: Any) -> str | None:
    if isinstance(item, dict):
        return item.get("url")
    return getattr(item, "url", None)


def _is_wan_model(model: str) -> bool:
    """wan* 系列走 DashScope 原生 ImageSynthesis，其余按名称进一步判断."""
    return model.lower().startswith("wan")


def _is_qwen_image_model(model: str) -> bool:
    """qwen-image* 系列走 MultiModalConversation（同步接口）."""
    return model.lower().startswith("qwen-image")


# ---------- 后端 A：DashScope 原生（wan* 模型） ----------
@_image_retry
def _request_image_dashscope(prompt: str, *, model: str, size: str) -> str:
    _ensure_api_key()
    _get_image_rate_limiter().acquire()

    rsp = ImageSynthesis.call(model=model, prompt=prompt, n=1, size=size)
    if rsp.status_code == 429:
        raise LLMError(f"ImageSynthesis 429 限速: code={rsp.code} msg={rsp.message}")
    if rsp.status_code != 200:
        raise LLMError(
            f"ImageSynthesis 失败 status={rsp.status_code} code={rsp.code} msg={rsp.message}"
        )
    results = getattr(rsp.output, "results", None) or []
    if not results:
        raise LLMError(f"ImageSynthesis 无 results: {rsp.output}")
    url = _extract_url(results[0])
    if not url:
        raise LLMError(f"ImageSynthesis 缺少 url: {results[0]}")
    return url


# ---------- 后端 B：DashScope MultiModalConversation（qwen-image* 模型） ----------

@_image_retry
def _request_image_multimodal(prompt: str, *, model: str, size: str) -> str:
    """qwen-image-2.0 系列：使用 MultiModalConversation 同步接口."""
    _ensure_api_key()
    _get_image_rate_limiter().acquire()

    messages = [{"role": "user", "content": [{"text": prompt}]}]
    rsp = MultiModalConversation.call(
        api_key=dashscope.api_key,
        model=model,
        messages=messages,
        stream=False,
        watermark=False,
        prompt_extend=False,  # 关闭模型自动扩写，保持 prompt 可控
        size=size,
    )
    if rsp.status_code == 429:
        raise LLMError(f"MultiModalConversation 429 限速: code={rsp.code} msg={rsp.message}")
    if rsp.status_code != 200:
        raise LLMError(
            f"MultiModalConversation 失败 status={rsp.status_code} "
            f"code={rsp.code} msg={rsp.message}"
        )
    try:
        img_url = rsp.output.choices[0].message.content[0]["image"]
    except (AttributeError, IndexError, KeyError, TypeError) as e:
        raise LLMError(f"MultiModalConversation 响应结构异常: {e}\noutput={rsp.output}") from e
    if not img_url:
        raise LLMError(f"MultiModalConversation 未返回 image URL: {rsp.output}")
    return img_url


# ---------- 后端 C：OpenAI 兼容（其他模型） ----------

@_image_retry
def _request_image_openai(prompt: str, *, model: str, size: str) -> str:
    client = get_openai_client()
    _get_image_rate_limiter().acquire()

    resp = client.images.generate(model=model, prompt=prompt, size=size, n=1)
    if not resp.data:
        raise LLMError("images.generate 返回 data 为空")
    url = resp.data[0].url
    if not url:
        raise LLMError("images.generate 未返回 url")
    return url


# ---------- 统一入口 ----------

def generate_image(
    prompt: str,
    dest: Path,
    *,
    model: str | None = None,
    size: str | None = None,
) -> Path:
    settings = get_settings()
    m = model or settings.qwen_image_model
    size = size or settings.qwen_image_size
    if _is_wan_model(m):
        url = _request_image_dashscope(prompt, model=m, size=size)
    elif _is_qwen_image_model(m):
        url = _request_image_multimodal(prompt, model=m, size=size)
    else:
        url = _request_image_openai(prompt, model=m, size=size)
    return download_image(url, dest, timeout=settings.qwen_timeout_seconds)
