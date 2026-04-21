"""Qwen-VL 多模态客户端：图像质检."""

from __future__ import annotations

import base64
import json
import mimetypes
from pathlib import Path
from typing import Any

from street_gen.clients.base import (
    LLMParseError,
    get_openai_client,
    get_rate_limiter,
    with_retry,
)
from street_gen.config import get_settings


def _image_to_data_url(path: Path) -> str:
    mime, _ = mimetypes.guess_type(str(path))
    mime = mime or "image/jpeg"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


@with_retry
def review_image(
    image_path: Path,
    system_prompt: str,
    user_prompt: str,
    *,
    model: str | None = None,
) -> dict[str, Any]:
    settings = get_settings()
    client = get_openai_client()
    get_rate_limiter().acquire()

    data_url = _image_to_data_url(image_path)
    resp = client.chat.completions.create(
        model=model or settings.qwen_vlm_model,
        messages=[
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": data_url}},
                    {"type": "text", "text": user_prompt},
                ],
            },
        ],
        response_format={"type": "json_object"},
        temperature=0.1,
    )
    content = (resp.choices[0].message.content or "").strip()
    if not content:
        raise LLMParseError("VLM 返回空内容")
    try:
        return json.loads(content)
    except json.JSONDecodeError as e:
        raise LLMParseError(f"VLM JSON 解析失败: {e}; 原文: {content[:200]}") from e
