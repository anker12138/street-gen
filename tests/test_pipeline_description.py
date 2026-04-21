from street_gen.pipeline.description import generate_description
from street_gen.planner import build_tasks


def test_generate_description_uses_chat_json(mocker):
    fake = {
        "scene_description": "中国城市道路场景，画面右侧两辆车违停，周围有行人和店铺，白天晴天。",
        "short_caption": "两辆机动车路边违停占用通行空间。",
    }
    spy = mocker.patch(
        "street_gen.pipeline.description.chat_json", return_value=fake
    )

    task = build_tasks(seed=7)[0]
    result = generate_description(task)

    assert result.scene_description == fake["scene_description"]
    assert result.short_caption == fake["short_caption"]

    args, kwargs = spy.call_args
    system_prompt, user_prompt = args[0], args[1]
    assert task.category in user_prompt
    assert task.subcategory in user_prompt
    assert task.scene_variables.road_type in user_prompt
    assert "城市治理街景数据集" in system_prompt
