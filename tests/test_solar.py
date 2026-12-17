from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from dhoop.models import Location, Scenario
from dhoop.solar import scenario_sun, solar_position

DELHI = Location(
    name="New Delhi",
    latitude=28.6139,
    longitude=77.2090,
    timezone="Asia/Kolkata"
)

DATA = Path(__file__).resolve().parents[1] / "data"

def moment(hour, minute=0):
    return datetime(
        2026, 12, 20, hour, minute,
        tzinfo=ZoneInfo("Asia/Kolkata")
    )

def test_winter_noon():
    sun = solar_position(DELHI, moment(12, 20))

    assert 37 < sun.elevation < 39
    assert 175 < sun.azimuth < 185
    assert sun.daylight

def test_morning_sun_is_eastward():
    sun = solar_position(DELHI, moment(9))

    assert 90 < sun.azimuth < 180
    assert sun.daylight

def test_afternoon_sun_is_westward():
    sun = solar_position(DELHI, moment(15))

    assert 180 < sun.azimuth < 270
    assert sun.daylight

def test_night():
    sun = solar_position(DELHI, moment(0))

    assert sun.elevation < 0
    assert not sun.daylight

def test_sun_rises_towards_noon():
    morning = solar_position(DELHI, moment(9))
    later = solar_position(DELHI, moment(11))

    assert later.elevation > morning.elevation

def test_timezone_equivalence():
    local = moment(10)
    utc = local.astimezone(timezone.utc)

    first = solar_position(DELHI, local)
    second = solar_position(DELHI, utc)

    assert first.elevation == pytest.approx(second.elevation)
    assert first.azimuth == pytest.approx(second.azimuth)

def test_naive_datetime_rejected():
    with pytest.raises(ValueError, match="timezone-aware"):
        solar_position(DELHI, datetime(2026, 12, 20, 10))

def test_scenario_position():
    scenario = Scenario.model_validate_json(
        (DATA / "care_home.json").read_text()
    )

    expected = solar_position(DELHI, moment(10))
    actual = scenario_sun(scenario, 600)

    assert actual.elevation == pytest.approx(expected.elevation)
    assert actual.azimuth == pytest.approx(expected.azimuth)
