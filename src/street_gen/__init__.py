"""街景数据集生成工具包."""

from street_gen.cli import app


def main() -> None:
    """`street-gen` 命令入口."""
    app()


__all__ = ["main"]
