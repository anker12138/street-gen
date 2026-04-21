from pathlib import Path

from street_gen.schema import MetadataRecord, SceneVariables
from street_gen.storage import append_record, load_completed_ids


def _record(rid: str, status: str = "ok") -> MetadataRecord:
    return MetadataRecord(
        id=rid,
        category="交通秩序",
        subcategory="车辆违停",
        scene_variables=SceneVariables(
            road_type="主干道",
            camera_angle="真实监控视角",
            time_of_day="白天",
            weather="晴天",
            location_relation="商圈",
        ),
        seed=1,
        status=status,  # type: ignore[arg-type]
    )


def test_load_completed_ids_missing_file(tmp_path: Path):
    assert load_completed_ids(tmp_path / "nope.jsonl") == set()


def test_append_and_load_roundtrip(tmp_path: Path):
    p = tmp_path / "metadata.jsonl"
    append_record(p, _record("a", "ok"))
    append_record(p, _record("b", "error"))
    append_record(p, _record("c", "pending"))  # 未完成不计入
    done = load_completed_ids(p)
    assert done == {"a", "b"}


def test_load_completed_ignores_bad_lines(tmp_path: Path):
    p = tmp_path / "metadata.jsonl"
    append_record(p, _record("a", "ok"))
    with p.open("a", encoding="utf-8") as f:
        f.write("not-json\n")
        f.write("\n")
    append_record(p, _record("b", "ok"))
    assert load_completed_ids(p) == {"a", "b"}
