"""pytest 共享 fixture：为测试提供假的 QWEN_API_KEY，避免触发 .env 校验差异。"""

from __future__ import annotations

import os

os.environ.setdefault("QWEN_API_KEY", "test-key")
