from datetime import date, time
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def minutes(value: time) -> int:
    return value.hour * 60 + value.minute


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Location(Model):
    name: str = Field(min_length=1)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    timezone: str

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError:
            raise ValueError("Unknown timezone") from None
        return value


class Obstacle(Model):
    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    x: float = Field(ge=0)
    y: float = Field(ge=0)
    width: float = Field(gt=0)
    depth: float = Field(gt=0)
    height: float = Field(gt=0)


class Seat(Model):
    id: str = Field(min_length=1)
    x: float = Field(ge=0)
    y: float = Field(ge=0)
    accessible: bool = False
    walking_distance: float = Field(ge=0)
    available: bool = True


class Resident(Model):
    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    wheelchair: bool = False
    max_walking_distance: float | None = Field(default=None, ge=0)
    available_from: time
    available_until: time
    preferred_time: time | None = None

    @model_validator(mode="after")
    def validate_availability(self):
        values = [self.available_from, self.available_until]

        if self.preferred_time is not None:
            values.append(self.preferred_time)

        for value in values:
            if value.tzinfo is not None or value.second or value.microsecond:
                raise ValueError("Use local times with minute precision")

        if self.available_from >= self.available_until:
            raise ValueError("Availability must have a positive duration")

        if self.preferred_time is not None:
            if not self.available_from <= self.preferred_time < self.available_until:
                raise ValueError("Preferred time must be within availability")

        return self


class Courtyard(Model):
    width: float = Field(gt=0, le=500)
    depth: float = Field(gt=0, le=500)
    obstacles: list[Obstacle] = Field(default_factory=list, max_length=100)
    seats: list[Seat] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def validate_layout(self):
        for items in (self.obstacles, self.seats):
            ids = [item.id for item in items]
            if len(ids) != len(set(ids)):
                raise ValueError("Layout IDs must be unique within each type")

        for obstacle in self.obstacles:
            if obstacle.x + obstacle.width > self.width:
                raise ValueError(f"Obstacle {obstacle.id} exceeds courtyard width")
            if obstacle.y + obstacle.depth > self.depth:
                raise ValueError(f"Obstacle {obstacle.id} exceeds courtyard depth")

        positions = set()

        for seat in self.seats:
            if seat.x > self.width or seat.y > self.depth:
                raise ValueError(f"Seat {seat.id} is outside the courtyard")

            position = (seat.x, seat.y)

            if position in positions:
                raise ValueError("Seats cannot occupy identical positions")

            positions.add(position)

            for obstacle in self.obstacles:
                inside_x = obstacle.x <= seat.x <= obstacle.x + obstacle.width
                inside_y = obstacle.y <= seat.y <= obstacle.y + obstacle.depth

                if inside_x and inside_y:
                    raise ValueError(f"Seat {seat.id} overlaps an obstacle")

        return self


class Scenario(Model):
    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    synthetic: bool = False
    location: Location
    date: date
    start_time: time
    end_time: time
    session_minutes: int = Field(default=20, ge=10, le=60, multiple_of=5)
    courtyard: Courtyard
    residents: list[Resident] = Field(min_length=1, max_length=200)

    @model_validator(mode="after")
    def validate_schedule(self):
        times = [self.start_time, self.end_time]

        for resident in self.residents:
            times.extend([resident.available_from, resident.available_until])

            if resident.preferred_time is not None:
                times.append(resident.preferred_time)

        for value in times:
            if value.tzinfo is not None or value.second or value.microsecond:
                raise ValueError("Use local times with minute precision")

        duration = minutes(self.end_time) - minutes(self.start_time)

        if duration < self.session_minutes:
            raise ValueError("Schedule must contain at least one session")

        if duration % self.session_minutes:
            raise ValueError("Schedule must contain complete sessions")

        ids = [resident.id for resident in self.residents]

        if len(ids) != len(set(ids)):
            raise ValueError("Resident IDs must be unique")

        return self
