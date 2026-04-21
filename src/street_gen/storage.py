"""metadata.jsonl 行级追加 + 已完成 id 索引."""

from __future__ import annotations

import json
import os
from pathlib import Path

from street_gen.schema import MetadataRecord, SampleTask


def load_completed_ids(path: Path) -> set[str]:
    """扫描 jsonl 提取已完成（status != pending）的 id；坏行忽略."""
    if not path.exists():
        return set()
    done: set[str] = set()
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            rid = obj.get("id")
            if rid and obj.get("status") in {"ok", "error"}:
                done.add(rid)
    return done


def append_record(path: Path, record: MetadataRecord) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    line = record.model_dump_json() + "\n"
    with path.open("a", encoding="utf-8") as f:
        f.write(line)
        f.flush()
        os.fsync(f.fileno())


def write_tasks(path: Path, tasks: list[SampleTask]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for t in tasks:
            f.write(t.model_dump_json() + "\n")


def iter_records(path: Path):
    """逐行读取 metadata.jsonl."""
    if not path.exists():
        return
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                continue
