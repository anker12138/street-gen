from street_gen.schema import (
    DescriptionResult,
    MetadataRecord,
    QAResult,
    SampleTask,
    SceneVariables,
)


def test_qa_result_validation():
    qa = QAResult(qa_result="pass", qa_notes="ok")
    assert qa.qa_result == "pass"


def test_metadata_record_default_status():
    rec = MetadataRecord(
        id="a",
        category="c",
        subcategory="s",
        scene_variables=SceneVariables(
            road_type="主干道",
            camera_angle="真实监控视角",
            time_of_day="白天",
            weather="晴天",
            location_relation="商圈",
        ),
        seed=1,
    )
    assert rec.status == "pending"


def test_description_result():
    r = DescriptionResult(scene_description="x", short_caption="y")
    assert r.short_caption == "y"


def test_sample_task_minimal():
    t = SampleTask(
        id="a",
        category="c",
        category_slug="c",
        subcategory="s",
        subcategory_slug="s",
        scene_variables=SceneVariables(
            road_type="主干道",
            camera_angle="真实监控视角",
            time_of_day="白天",
            weather="晴天",
            location_relation="商圈",
        ),
        seed=1,
    )
    assert t.id == "a"
