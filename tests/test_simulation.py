from pathlib import Path

import pytest

from dhoop import simulation
from dhoop.models import Scenario
from dhoop.solar import SolarPosition

DATA = Path(__file__).resolve().parents[1] / "data"

@pytest.fixture
def scenario():
    return Scenario.model_validate_json(
        (DATA / "care_home.json").read_text()
    )

def test_complete_simulation(scenario):
    result = simulation.simulate(scenario)

    assert len(result.frames) == 181
    assert len(result.sessions) == 90

    assert result.frames[0].minute == 540
    assert result.frames[-1].minute == 720

    for session in result.sessions:
        assert session.duration == 20
        assert 0 <= session.sunlit_minutes <= 20

def test_unobstructed_daylight(scenario, monkeypatch):
    scenario.courtyard.obstacles.clear()

    monkeypatch.setattr(
        simulation,
        "scenario_sun",
        lambda scenario, minute: SolarPosition(180, 45)
    )

    result = simulation.simulate(scenario)

    assert all(session.fully_sunlit for session in result.sessions)

def test_interruption_invalidates_session(scenario, monkeypatch):
    scenario.courtyard.obstacles.clear()

    def position(scenario, minute):
        return SolarPosition(180, -1 if minute == 550 else 45)

    monkeypatch.setattr(simulation, "scenario_sun", position)

    result = simulation.simulate(scenario)

    first = next(
        session for session in result.sessions
        if session.start == 540
    )

    assert first.sunlit_minutes == 18
    assert not first.fully_sunlit

def test_shared_boundary_is_checked(scenario, monkeypatch):
    scenario.courtyard.obstacles.clear()

    def position(scenario, minute):
        return SolarPosition(180, -1 if minute == 560 else 45)

    monkeypatch.setattr(simulation, "scenario_sun", position)

    result = simulation.simulate(scenario)

    affected = [
        session for session in result.sessions
        if session.start in (540, 560)
    ]

    assert len(affected) == 20
    assert all(session.sunlit_minutes == 19 for session in affected)

def test_seat_closure_does_not_change_sunlight(scenario):
    before = simulation.simulate(scenario)

    scenario.courtyard.seats[0].available = False

    after = simulation.simulate(scenario)

    assert before == after
