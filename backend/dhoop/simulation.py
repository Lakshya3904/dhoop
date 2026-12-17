from dataclasses import dataclass
from math import hypot

from dhoop.geometry import Polygon, is_sunlit, shadow_polygon
from dhoop.models import Scenario, minutes
from dhoop.solar import SolarPosition, scenario_sun

@dataclass(frozen=True)
class Frame:
    minute: int
    sun: SolarPosition
    shadows: list[Polygon]
    sunlit_seats: frozenset[str]

@dataclass(frozen=True)
class SeatSession:
    seat_id: str
    start: int
    end: int
    sunlit_minutes: int

    @property
    def duration(self) -> int:
        return self.end - self.start

    @property
    def fully_sunlit(self) -> bool:
        return self.sunlit_minutes == self.duration

@dataclass(frozen=True)
class Simulation:
    frames: tuple[Frame, ...]
    sessions: tuple[SeatSession, ...]

def build_frame(scenario: Scenario, minute: int) -> Frame:
    sun = scenario_sun(scenario, minute)
    courtyard = scenario.courtyard

    if not sun.daylight:
        return Frame(minute, sun, [], frozenset())

    diagonal = hypot(courtyard.width, courtyard.depth)

    shadows = [
        shadow_polygon(obstacle, sun, max_length=diagonal)
        for obstacle in courtyard.obstacles
    ]

    sunlit = frozenset(
        seat.id
        for seat in courtyard.seats
        if is_sunlit((seat.x, seat.y), sun, shadows)
    )

    return Frame(minute, sun, shadows, sunlit)

def simulate(scenario: Scenario) -> Simulation:
    start = minutes(scenario.start_time)
    end = minutes(scenario.end_time)
    duration = scenario.session_minutes

    frames = tuple(
        build_frame(scenario, minute)
        for minute in range(start, end + 1)
    )

    sessions = []

    for session_start in range(start, end, duration):
        session_end = session_start + duration
        offset = session_start - start

        counts = {
            seat.id: 0
            for seat in scenario.courtyard.seats
        }

        for index in range(offset, offset + duration):
            lit = frames[index].sunlit_seats & frames[index + 1].sunlit_seats

            for seat_id in lit:
                counts[seat_id] += 1

        for seat_id, count in counts.items():
            sessions.append(SeatSession(
                seat_id=seat_id,
                start=session_start,
                end=session_end,
                sunlit_minutes=count
            ))

    return Simulation(frames, tuple(sessions))
