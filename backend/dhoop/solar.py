from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from astral import Observer
from astral.sun import azimuth, elevation

from dhoop.models import Location, Scenario

@dataclass(frozen=True)
class SolarPosition:
    azimuth: float
    elevation: float

    @property
    def daylight(self) -> bool:
        return self.elevation > 0

def solar_position(location: Location, moment: datetime) -> SolarPosition:
    if moment.utcoffset() is None:
        raise ValueError("Solar calculations require a timezone-aware datetime")

    observer = Observer(
        latitude=location.latitude,
        longitude=location.longitude
    )

    return SolarPosition(
        azimuth=azimuth(observer, moment),
        elevation=elevation(observer, moment, with_refraction=False)
    )

def local_moment(scenario: Scenario, minute: int) -> datetime:
    zone = ZoneInfo(scenario.location.timezone)
    local = datetime.combine(scenario.date, datetime.min.time())
    local += timedelta(minutes=minute)

    first = local.replace(tzinfo=zone, fold=0)
    second = local.replace(tzinfo=zone, fold=1)

    if first.utcoffset() != second.utcoffset():
        raise ValueError("Ambiguous or nonexistent local time")

    return first

def scenario_sun(scenario: Scenario, minute: int) -> SolarPosition:
    moment = local_moment(scenario, minute)
    return solar_position(scenario.location, moment)
