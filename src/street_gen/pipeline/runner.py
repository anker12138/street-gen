"""并发编排：描述 -> 图像 -> 质检 -> 写 jsonl，支持断点续跑."""

from __future__ import annotations

import threading
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Iterable

from tqdm import tqdm

from street_gen.config import get_settings
from street_gen.pipeline.description import generate_description
from street_gen.pipeline.image import generate_sample_image
from street_gen.pipeline.prompts import prompt_version
from street_gen.pipeline.qa import qa_sample
from street_gen.schema import MetadataRecord, SampleTask
from street_gen.storage import append_record, load_completed_ids
from street_gen.utils.logging import logger

_write_lock = threading.Lock()


def _process_one(task: SampleTask) -> MetadataRecord:
    """串行执行三步，返回带状态的记录；任何异常被捕获写入 error 字段."""
    settings = get_settings()
    record = MetadataRecord(
        id=task.id,
        category=task.category,
        subcategory=task.subcategory,
        scene_variables=task.scene_variables,
        seed=task.seed,
        text_model=settings.qwen_text_model,
        image_model=settings.qwen_image_model,
        review_model=settings.qwen_vlm_model,
        description_prompt_version=prompt_version("description_system"),
        image_prompt_version=prompt_version("image_system"),
        qa_prompt_version=prompt_version("qa_system"),
    )

    # Step 1: 描述
    try:
        desc = generate_description(task)
    except Exception as e:  # noqa: BLE001
        logger.exception("[{}] description failed: {}", task.id, e)
        record.status = "error"
        record.error_stage = "description"
        record.error = f"{type(e).__name__}: {e}"
        return record

    record.scene_description = desc.scene_description
    record.short_caption = desc.short_caption
    record.problem_description = desc.short_caption

    # Step 2: 图像
    try:
        img_path = generate_sample_image(task, desc.scene_description)
    except Exception as e:  # noqa: BLE001
        logger.exception("[{}] image failed: {}", task.id, e)
        record.status = "error"
        record.error_stage = "image"
        record.error = f"{type(e).__name__}: {e}"
        return record

    # try:
    #     rel = img_path.resolve().relative_to(settings.data_dir.resolve())
    #     record.image_path = str(Path("data") / rel)
    # except ValueError:
    #     record.image_path = str(img_path)
    
    record.image_path = str(img_path.resolve())

    # Step 3: 质检
    try:
        qa = qa_sample(task, img_path, desc.short_caption)
        record.qa_result = qa.qa_result
        record.qa_notes = qa.qa_notes
    except Exception as e:  # noqa: BLE001
        logger.exception("[{}] qa failed: {}", task.id, e)
        record.status = "error"
        record.error_stage = "qa"
        record.error = f"{type(e).__name__}: {e}"
        return record

    record.status = "ok"
    return record


def run(
    tasks: Iterable[SampleTask],
    metadata_path: Path,
    *,
    workers: int | None = None,
    resume: bool = True,
) -> dict[str, int]:
    """执行流水线，返回简单计数."""
    settings = get_settings()
    workers = workers or settings.qwen_concurrency

    tasks = list(tasks)
    completed = load_completed_ids(metadata_path) if resume else set()
    pending = [t for t in tasks if t.id not in completed]

    logger.info(
        "tasks total={} completed={} pending={} workers={}",
        len(tasks),
        len(completed),
        len(pending),
        workers,
    )

    stats = {"ok": 0, "error": 0, "pass": 0, "fail": 0, "skipped": len(completed)}
    if not pending:
        return stats

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(_process_one, t): t for t in pending}
        with tqdm(total=len(futures), desc="generating", unit="sample") as pbar:
            for fut in as_completed(futures):
                t = futures[fut]
                try:
                    record = fut.result()
                except Exception as e:  # noqa: BLE001
                    logger.error(
                        "[{}] unexpected: {}\n{}", t.id, e, traceback.format_exc()
                    )
                    record = MetadataRecord(
                        id=t.id,
                        category=t.category,
                        subcategory=t.subcategory,
                        scene_variables=t.scene_variables,
                        seed=t.seed,
                        status="error",
                        error=f"{type(e).__name__}: {e}",
                    )

                with _write_lock:
                    append_record(metadata_path, record)

                if record.status == "ok":
                    stats["ok"] += 1
                    if record.qa_result == "pass":
                        stats["pass"] += 1
                    elif record.qa_result == "fail":
                        stats["fail"] += 1
                else:
                    stats["error"] += 1
                pbar.update(1)
                pbar.set_postfix(ok=stats["ok"], err=stats["error"], pass_=stats["pass"])

    return stats
