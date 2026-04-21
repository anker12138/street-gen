"""根据配置生成全部样本任务（场景变量采样）."""

from __future__ import annotations

import random

from street_gen.config import (
    CategoriesConfig,
    SceneVariablesConfig,
    get_categories,
    get_scene_variables,
    get_settings,
)
from street_gen.schema import SampleTask, SceneVariables


def _sample_scene(rng: random.Random, vars_cfg: SceneVariablesConfig) -> SceneVariables:
    return SceneVariables(
        road_type=rng.choice(vars_cfg.road_type),
        camera_angle=rng.choice(vars_cfg.camera_angle),
        time_of_day=rng.choice(vars_cfg.time_of_day),
        weather=rng.choice(vars_cfg.weather),
        location_relation=rng.choice(vars_cfg.location_relation),
    )


def build_tasks(
    categories: CategoriesConfig | None = None,
    scene_vars: SceneVariablesConfig | None = None,
    seed: int | None = None,
) -> list[SampleTask]:
    """按配置展开全部子类 × samples_per_subcategory 任务."""
    cats = categories or get_categories()
    vars_cfg = scene_vars or get_scene_variables()
    base_seed = seed if seed is not None else get_settings().plan_random_seed

    rng = random.Random(base_seed)
    tasks: list[SampleTask] = []

    for cat in cats.categories:
        for sub in cat.subcategories:
            for idx in range(1, cats.samples_per_subcategory + 1):
                sample_seed = rng.randrange(1, 2**31 - 1)
                scene = _sample_scene(rng, vars_cfg)
                task_id = f"{cat.slug}__{sub.slug}__{idx:04d}"
                tasks.append(
                    SampleTask(
                        id=task_id,
                        category=cat.name,
                        category_slug=cat.slug,
                        subcategory=sub.name,
                        subcategory_slug=sub.slug,
                        scene_variables=scene,
                        seed=sample_seed,
                    )
                )

    return tasks
