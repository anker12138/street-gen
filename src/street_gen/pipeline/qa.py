"""图像质检步骤."""

from __future__ import annotations

from pathlib import Path

from street_gen.clients.qwen_vlm import review_image
from street_gen.config import load_prompt
from street_gen.schema import QAResult, SampleTask


_USER_TEMPLATE = """\
- 一级类别：{category}
- 子问题：{subcategory}
- 描述：{short_caption}
请按系统提示词的规则审核这张图片，输出 JSON。
"""


def qa_sample(
    task: SampleTask,
    image_path: Path,
    short_caption: str,
    *,
    model: str | None = None,
) -> QAResult:
    system_prompt = load_prompt("qa_system")
    user_prompt = _USER_TEMPLATE.format(
        category=task.category,
        subcategory=task.subcategory,
        short_caption=short_caption,
    )
    raw = review_image(image_path, system_prompt, user_prompt, model=model)

    result = (raw.get("qa_result") or "").strip().lower()
    if result not in {"pass", "fail"}:
        result = "fail"
    return QAResult(qa_result=result, qa_notes=str(raw.get("qa_notes", "")).strip())
