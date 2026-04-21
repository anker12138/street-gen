"""Qwen 文本（OpenAI 兼容）客户端：强制 JSON 输出."""

from __future__ import annotations

import json
from typing import Any

from street_gen.clients.base import (
    LLMParseError,
    get_openai_client,
    get_rate_limiter,
    with_retry,
)
from street_gen.config import get_settings


@with_retry
def chat_json(system_prompt: str, user_prompt: str, *, model: str | None = None) -> dict[str, Any]:
    """调用 chat.completions，要求 JSON 对象返回."""
    settings = get_settings()
    client = get_openai_client()
    get_rate_limiter().acquire()

    resp = client.chat.completions.create(
        model=model or settings.qwen_text_model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0.8,
    )
    content = (resp.choices[0].message.content or "").strip()
    if not content:
        raise LLMParseError("文本模型返回空内容")
    try:
        return json.loads(content)
    except json.JSONDecodeError as e:
        raise LLMParseError(f"无法解析 JSON: {e}; 原文: {content[:200]}") from e
