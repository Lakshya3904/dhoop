import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from dhoop.models import Scenario


DATA = Path(__file__).resolve().parents[1] / "data"


def load_data(name="care_home"):
    return json.loads((DATA / f"{name}.json").read_text())


@pytest.mark.parametrize("name,residents,seats", [
    ("small", 8, 4),
    ("care_home", 24, 10),
    ("large", 100, 25)
])
def test_demo_datasets(name, residents, seats):
    scenario = Scenario.model_validate(load_data(name))

    assert scenario.synthetic
    assert len(scenario.residents) == residents
    assert len(scenario.courtyard.seats) == seats


def test_invalid_timezone():
    data = load_data()
    data["location"]["timezone"] = "Invalid/Timezone"

    with pytest.raises(ValidationError, match="Unknown timezone"):
        Scenario.model_validate(data)


def test_invalid_latitude():
    data = load_data()
    data["location"]["latitude"] = 100

    with pytest.raises(ValidationError):
        Scenario.model_validate(data)


def test_seat_outside_courtyard():
    data = load_data()
    data["courtyard"]["seats"][0]["x"] = 100

    with pytest.raises(ValidationError, match="outside the courtyard"):
        Scenario.model_validate(data)


def test_seat_inside_building():
    data = load_data()
    data["courtyard"]["seats"][0]["y"] = 2

    with pytest.raises(ValidationError, match="overlaps an obstacle"):
        Scenario.model_validate(data)


def test_duplicate_seat_ids():
    data = load_data()
    seats = data["courtyard"]["seats"]
    seats[1]["id"] = seats[0]["id"]

    with pytest.raises(ValidationError, match="Layout IDs must be unique"):
        Scenario.model_validate(data)


def test_duplicate_seat_positions():
    data = load_data()
    seats = data["courtyard"]["seats"]
    seats[1]["x"] = seats[0]["x"]
    seats[1]["y"] = seats[0]["y"]

    with pytest.raises(ValidationError, match="identical positions"):
        Scenario.model_validate(data)


def test_duplicate_resident_ids():
    data = load_data()
    data["residents"][1]["id"] = data["residents"][0]["id"]

    with pytest.raises(ValidationError, match="Resident IDs must be unique"):
        Scenario.model_validate(data)


def test_invalid_resident_availability():
    data = load_data()
    data["residents"][0]["available_until"] = "08:00"

    with pytest.raises(ValidationError, match="positive duration"):
        Scenario.model_validate(data)


def test_preference_outside_availability():
    data = load_data()
    data["residents"][0]["preferred_time"] = "15:00"

    with pytest.raises(ValidationError, match="within availability"):
        Scenario.model_validate(data)


def test_invalid_session_duration():
    data = load_data()
    data["session_minutes"] = 0

    with pytest.raises(ValidationError):
        Scenario.model_validate(data)


def test_incomplete_session():
    data = load_data()
    data["end_time"] = "12:10"

    with pytest.raises(ValidationError, match="complete sessions"):
        Scenario.model_validate(data)


def test_obstacle_outside_courtyard():
    data = load_data()
    data["courtyard"]["obstacles"][0]["width"] = 30

    with pytest.raises(ValidationError, match="exceeds courtyard width"):
        Scenario.model_validate(data)

def test_standard_and_constrained_route_data():
    standard = Scenario.model_validate(load_data("care_home"))
    constrained = Scenario.model_validate(load_data("constrained"))

    assert standard.synthetic
    assert constrained.synthetic

    for seat in standard.courtyard.seats:
        expected = abs(seat.x - 12) + seat.y - 4
        assert seat.walking_distance == expected

    for seat in constrained.courtyard.seats:
        assert seat.walking_distance == seat.x + seat.y - 4

    assert standard.residents == constrained.residents
