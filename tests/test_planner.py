from street_gen.config import get_categories
from street_gen.planner import build_tasks


def test_build_tasks_total_and_unique_ids():
    cats = get_categories()
    expected = sum(len(c.subcategories) for c in cats.categories) * cats.samples_per_subcategory

    tasks = build_tasks(seed=42)
    assert len(tasks) == expected
    assert expected == 310, "方案约定共 310 条样本"

    ids = [t.id for t in tasks]
    assert len(set(ids)) == len(ids), "id 必须唯一"


def test_build_tasks_per_subcategory_count():
    cats = get_categories()
    tasks = build_tasks(seed=1)
    counts: dict[tuple[str, str], int] = {}
    for t in tasks:
        counts[(t.category, t.subcategory)] = counts.get((t.category, t.subcategory), 0) + 1
    assert all(v == cats.samples_per_subcategory for v in counts.values())


def test_build_tasks_deterministic_with_same_seed():
    a = build_tasks(seed=123)
    b = build_tasks(seed=123)
    assert [t.model_dump() for t in a] == [t.model_dump() for t in b]
