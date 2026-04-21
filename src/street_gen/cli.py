"""命令行入口."""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from street_gen.config import get_settings
from street_gen.pipeline.runner import run as run_pipeline
from street_gen.planner import build_tasks
from street_gen.storage import iter_records, write_tasks
from street_gen.utils.logging import setup_logger

app = typer.Typer(add_completion=False, help="街景城市治理数据集生成 CLI")
console = Console()


def _bootstrap() -> None:
    settings = get_settings()
    setup_logger(settings.log_dir)


@app.command()
def plan(
    output: Optional[Path] = typer.Option(
        None, "--output", "-o", help="任务清单输出 jsonl，默认 data/tasks.jsonl"
    ),
    seed: Optional[int] = typer.Option(None, "--seed", help="覆盖随机种子"),
) -> None:
    """生成全部 SampleTask 并写入 jsonl，不调用任何模型."""
    _bootstrap()
    settings = get_settings()
    tasks = build_tasks(seed=seed)
    out = output or settings.tasks_path
    write_tasks(out, tasks)

    # 统计
    by_cat = Counter(t.category for t in tasks)
    table = Table(title=f"plan: {len(tasks)} tasks -> {out}")
    table.add_column("category")
    table.add_column("count", justify="right")
    for k, v in by_cat.items():
        table.add_row(k, str(v))
    console.print(table)


@app.command()
def run(
    workers: Optional[int] = typer.Option(None, "--workers", "-w"),
    limit: Optional[int] = typer.Option(None, "--limit", "-n", help="只跑前 N 条"),
    category: Optional[str] = typer.Option(None, "--category", "-c", help="按一级类别筛选"),
    subcategory: Optional[str] = typer.Option(None, "--subcategory", help="按子问题筛选"),
    no_resume: bool = typer.Option(False, "--no-resume", help="忽略已完成 id 全量重跑"),
    metadata: Optional[Path] = typer.Option(None, "--metadata", help="metadata.jsonl 路径"),
) -> None:
    """执行三段式流水线：描述 -> 图像 -> 质检."""
    _bootstrap()
    settings = get_settings()
    tasks = build_tasks()

    if category:
        tasks = [t for t in tasks if t.category == category]
    if subcategory:
        tasks = [t for t in tasks if t.subcategory == subcategory]
    if limit:
        tasks = tasks[:limit]

    if not tasks:
        console.print("[yellow]没有匹配的任务[/yellow]")
        raise typer.Exit(code=0)

    stats = run_pipeline(
        tasks,
        metadata or settings.metadata_path,
        workers=workers,
        resume=not no_resume,
    )

    table = Table(title="run summary")
    for k, v in stats.items():
        table.add_row(k, str(v))
    console.print(table)


@app.command()
def stats(
    metadata: Optional[Path] = typer.Option(None, "--metadata"),
) -> None:
    """统计 metadata.jsonl 完成情况和质检通过率."""
    _bootstrap()
    settings = get_settings()
    path = metadata or settings.metadata_path
    if not path.exists():
        console.print(f"[red]未找到 {path}[/red]")
        raise typer.Exit(code=1)

    by_sub: dict[tuple[str, str], Counter] = defaultdict(Counter)
    total = Counter()
    for obj in iter_records(path):
        key = (obj.get("category", "?"), obj.get("subcategory", "?"))
        status = obj.get("status", "?")
        qa = obj.get("qa_result")
        by_sub[key][status] += 1
        if qa:
            by_sub[key][f"qa_{qa}"] += 1
        total[status] += 1
        if qa:
            total[f"qa_{qa}"] += 1

    table = Table(title=f"stats: {path}")
    table.add_column("category")
    table.add_column("subcategory")
    table.add_column("ok", justify="right")
    table.add_column("error", justify="right")
    table.add_column("pass", justify="right")
    table.add_column("fail", justify="right")
    for (cat, sub), c in sorted(by_sub.items()):
        table.add_row(
            cat, sub, str(c["ok"]), str(c["error"]), str(c["qa_pass"]), str(c["qa_fail"])
        )
    console.print(table)
    console.print(
        f"[bold]TOTAL[/bold] ok={total['ok']} error={total['error']} "
        f"pass={total['qa_pass']} fail={total['qa_fail']}"
    )


@app.command()
def redo(
    status: str = typer.Option("error", "--status", help="要重跑的状态：error / fail"),
    metadata: Optional[Path] = typer.Option(None, "--metadata"),
) -> None:
    """从 metadata.jsonl 中删除指定状态的记录，下次 run 会重新生成."""
    _bootstrap()
    settings = get_settings()
    path = metadata or settings.metadata_path
    if not path.exists():
        console.print(f"[red]未找到 {path}[/red]")
        raise typer.Exit(code=1)

    keep = []
    removed = 0
    for obj in iter_records(path):
        if status == "error" and obj.get("status") == "error":
            removed += 1
            continue
        if status == "fail" and obj.get("qa_result") == "fail":
            removed += 1
            continue
        keep.append(obj)

    with path.open("w", encoding="utf-8") as f:
        for obj in keep:
            f.write(json.dumps(obj, ensure_ascii=False) + "\n")
    console.print(f"removed {removed} records (status={status}); next run will regenerate them.")


if __name__ == "__main__":
    app()
