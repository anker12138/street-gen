from pathlib import Path

from street_gen.pipeline import runner as runner_mod
from street_gen.planner import build_tasks
from street_gen.schema import MetadataRecord, SceneVariables
from street_gen.storage import append_record


def _ok_record(rid: str) -> MetadataRecord:
    return MetadataRecord(
        id=rid,
        category="x",
        subcategory="y",
        scene_variables=SceneVariables(
            road_type="主干道",
            camera_angle="真实监控视角",
            time_of_day="白天",
            weather="晴天",
            location_relation="商圈",
        ),
        seed=1,
        status="ok",
    )


def test_runner_skips_completed(tmp_path: Path, mocker):
    metadata = tmp_path / "metadata.jsonl"
    tasks = build_tasks(seed=11)[:5]

    # 预置前 3 条已完成
    for t in tasks[:3]:
        append_record(metadata, _ok_record(t.id))

    called: list[str] = []

    def fake_process(task):
        called.append(task.id)
        rec = _ok_record(task.id)
        rec.qa_result = "pass"
        return rec

    mocker.patch.object(runner_mod, "_process_one", side_effect=fake_process)

    stats = runner_mod.run(tasks, metadata, workers=2, resume=True)

    # 仅处理后 2 条
    assert sorted(called) == sorted([t.id for t in tasks[3:]])
    assert stats["skipped"] == 3
    assert stats["ok"] == 2
    assert stats["pass"] == 2
