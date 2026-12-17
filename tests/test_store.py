from dataclasses import replace
from pathlib import Path
from time import time

from dhoop.models import Scenario
from dhoop.scheduler import Schedule
from dhoop.store import MemoryPlanStore, Plan


DATA = Path(__file__).resolve().parents[1] / "data"


def make_plan():
    scenario = Scenario.model_validate_json(
        (DATA / "small.json").read_text()
    )

    return Plan(
        scenario=scenario,
        schedule=Schedule((), ()),
        version=1,
        effective_minute=540,
        expires_at=int(time()) + 3600
    )


def test_compare_and_swap():
    store = MemoryPlanStore()
    original = make_plan()

    store.create("plan", original)

    updated = replace(original, version=2)

    assert store.replace("plan", 1, updated)
    assert not store.replace("plan", 1, updated)
    assert store.get("plan").version == 2


def test_expired_plan():
    store = MemoryPlanStore()

    expired = replace(
        make_plan(), expires_at=int(time()) - 1
    )

    store.create("plan", expired)

    assert store.get("plan") is None
    assert not store.replace("plan", 1, expired)
