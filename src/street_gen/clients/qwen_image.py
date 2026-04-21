"""Qwen 文生图客户端（DashScope 原生 ImageSynthesis）.

DashScope OpenAI 兼容模式不支持 images.generations，必须使用原生 SDK。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import dashscope
from dashscope import ImageSynthesis

from street_gen.clients.base import LLMError, get_rate_limiter, with_retry
from street_gen.config import get_settings
from street_gen.utils.io import download_image


def _ensure_api_key() -> None:
    settings = get_settings()
    if not dashscope.api_key:
        dashscope.api_key = settings.qwen_api_key


def _extract_url(item: Any) -> str | None:
    if isinstance(item, dict):
        return item.get("url")
    return getattr(item, "url", None)


@with_retry
def _request_image(prompt: str, *, model: str, size: str) -> str:
    _ensure_api_key()
    get_rate_limiter().acquire()

    rsp = ImageSynthesis.call(
        model=model,
        prompt=prompt,
        n=1,
        size=size,
    )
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


def generate_image(
    prompt: str,
    dest: Path,
    *,
    model: str | None = None,
    size: str = "1024*1024",
) -> Path:
    settings = get_settings()
    url = _request_image(prompt, model=model or settings.qwen_image_model, size=size)
    return download_image(url, dest, timeout=settings.qwen_timeout_seconds)
