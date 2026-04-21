"""问题描述生成步骤."""

from __future__ import annotations

from street_gen.clients.qwen_text import chat_json
from street_gen.config import load_prompt
from street_gen.schema import DescriptionResult, SampleTask


_USER_TEMPLATE = """\
- 一级类别：{category}
- 子问题：{subcategory}
- 道路类型：{road_type}
- 拍摄视角：{camera_angle}
- 时间：{time_of_day}
- 天气：{weather}
- 城市场景：{location_relation}
"""


def generate_description(task: SampleTask, *, model: str | None = None) -> DescriptionResult:
    system_prompt = load_prompt("description_system")
    user_prompt = _USER_TEMPLATE.format(
        category=task.category,
        subcategory=task.subcategory,
        **task.scene_variables.model_dump(),
    )
    raw = chat_json(system_prompt, user_prompt, model=model)
    return DescriptionResult.model_validate(raw)
