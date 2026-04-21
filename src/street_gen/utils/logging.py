"""统一日志配置（loguru）."""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

from loguru import logger

_configured = False


def setup_logger(log_dir: Path, level: str = "INFO") -> None:
    """初始化 loguru：stderr + 滚动文件."""
    global _configured
    if _configured:
        return
    log_dir.mkdir(parents=True, exist_ok=True)
    logger.remove()
    logger.add(sys.stderr, level=level, enqueue=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    logger.add(
        log_dir / f"run_{ts}.log",
        level="DEBUG",
        rotation="20 MB",
        retention=10,
        encoding="utf-8",
        enqueue=True,
    )
    _configured = True


__all__ = ["setup_logger", "logger"]
