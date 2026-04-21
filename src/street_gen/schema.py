"""数据模型定义."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class SceneVariables(BaseModel):
    road_type: str
    camera_angle: str
    time_of_day: str
    weather: str
    location_relation: str


class SampleTask(BaseModel):
    """计划阶段产出的任务记录，唯一确定一条样本."""

    id: str
    category: str
    category_slug: str
    subcategory: str
    subcategory_slug: str
    scene_variables: SceneVariables
    seed: int


class DescriptionResult(BaseModel):
    scene_description: str
    short_caption: str


class QAResult(BaseModel):
    qa_result: Literal["pass", "fail"]
    qa_notes: str = ""


class MetadataRecord(BaseModel):
    """metadata.jsonl 单行记录."""

    id: str
    category: str
    subcategory: str
    image_path: str | None = None

    scene_variables: SceneVariables
    scene_description: str | None = None
    short_caption: str | None = None
    problem_description: str | None = None  # = short_caption 的别名输出

    description_prompt_version: str | None = None
    image_prompt_version: str | None = None
    qa_prompt_version: str | None = None

    seed: int
    text_model: str | None = None
    image_model: str | None = None
    review_model: str | None = None

    qa_result: Literal["pass", "fail", "error"] | None = None
    qa_notes: str = ""

    status: Literal["pending", "ok", "error"] = "pending"
    error: str | None = None
    error_stage: Literal["description", "image", "qa"] | None = Field(default=None)
