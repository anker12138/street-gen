"""项目级配置：环境变量 + YAML 配置加载."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """从 .env / 环境变量加载的运行时配置."""

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    qwen_api_key: str = Field(..., alias="QWEN_API_KEY")
    qwen_base_url: str = Field(
        "https://dashscope.aliyuncs.com/compatible-mode/v1",
        alias="QWEN_BASE_URL",
    )
    qwen_timeout_seconds: float = Field(120.0, alias="QWEN_TIMEOUT_SECONDS")
    qwen_max_retries: int = Field(3, alias="QWEN_MAX_RETRIES")
    qwen_retry_backoff_seconds: float = Field(2.0, alias="QWEN_RETRY_BACKOFF_SECONDS")
    qwen_min_interval_seconds: float = Field(0.25, alias="QWEN_MIN_INTERVAL_SECONDS")
    qwen_image_min_interval_seconds: float = Field(3.0, alias="QWEN_IMAGE_MIN_INTERVAL_SECONDS")
    qwen_image_max_retries: int = Field(5, alias="QWEN_IMAGE_MAX_RETRIES")
    qwen_image_size: str = Field("1024*768", alias="QWEN_IMAGE_SIZE")
    qwen_concurrency: int = Field(8, alias="QWEN_CONCURRENCY")

    qwen_text_model: str = Field("qwen-plus", alias="QWEN_TEXT_MODEL")
    qwen_image_model: str = Field("wan2.2-t2i-flash", alias="QWEN_IMAGE_MODEL")
    qwen_vlm_model: str = Field("qwen-vl-max", alias="QWEN_VLM_MODEL")

    data_dir: Path = Field(PROJECT_ROOT / "data", alias="DATA_DIR")
    log_dir: Path = Field(PROJECT_ROOT / "logs", alias="LOG_DIR")

    plan_random_seed: int = Field(20260421, alias="PLAN_RANDOM_SEED")

    @property
    def images_dir(self) -> Path:
        return self.data_dir / "images"

    @property
    def metadata_path(self) -> Path:
        return self.data_dir / "metadata.jsonl"

    @property
    def tasks_path(self) -> Path:
        return self.data_dir / "tasks.jsonl"


class Subcategory(BaseModel):
    name: str
    slug: str


class Category(BaseModel):
    name: str
    slug: str
    subcategories: list[Subcategory]


class CategoriesConfig(BaseModel):
    samples_per_subcategory: int
    categories: list[Category]


class SceneVariablesConfig(BaseModel):
    road_type: list[str]
    camera_angle: list[str]
    time_of_day: list[str]
    weather: list[str]
    location_relation: list[str]


def _load_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]


@lru_cache(maxsize=1)
def get_categories(path: Path | None = None) -> CategoriesConfig:
    p = path or PROJECT_ROOT / "configs" / "categories.yaml"
    return CategoriesConfig.model_validate(_load_yaml(p))


@lru_cache(maxsize=1)
def get_scene_variables(path: Path | None = None) -> SceneVariablesConfig:
    p = path or PROJECT_ROOT / "configs" / "scene_variables.yaml"
    return SceneVariablesConfig.model_validate(_load_yaml(p))


def load_prompt(name: str) -> str:
    """从 prompts/ 目录读取提示词模板."""
    p = PROJECT_ROOT / "prompts" / f"{name}.txt"
    return p.read_text(encoding="utf-8")
