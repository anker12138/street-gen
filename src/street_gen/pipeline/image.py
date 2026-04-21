"""文生图步骤."""

from __future__ import annotations

from pathlib import Path

from street_gen.clients.qwen_image import generate_image
from street_gen.config import get_settings, load_prompt
from street_gen.schema import SampleTask


def render_image_prompt(scene_description: str) -> str:
    template = load_prompt("image_system")
    return template.format(scene_description=scene_description)


def generate_sample_image(
    task: SampleTask,
    scene_description: str,
    *,
    model: str | None = None,
    size: str = "1024*1024",
) -> Path:
    settings = get_settings()
    dest = settings.images_dir / task.category_slug / f"{task.id}.jpg"
    prompt = render_image_prompt(scene_description)
    return generate_image(prompt, dest, model=model, size=size)
