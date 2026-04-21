"""提示词版本指纹（用于 metadata 复现）."""

from __future__ import annotations

import hashlib
from functools import lru_cache

from street_gen.config import load_prompt


@lru_cache(maxsize=8)
def prompt_version(name: str) -> str:
    """返回提示词文件 sha256 前 12 位."""
    text = load_prompt(name)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]
