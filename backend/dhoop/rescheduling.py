from dataclasses import dataclass

from dhoop.models import Scenario, minutes
from dhoop.scheduler import Assignment, Schedule, optimize_schedule
from dhoop.simulation import Simulation, simulate


@dataclass(frozen=True)
class ScheduleChange:
    resident_id: str
    kind: str
    before: Assignment | None
    after: Assignment | None


@dataclass(frozen=True)
class RepairResult:
    schedule: Schedule
    changes: tuple[ScheduleChange, ...]
    frozen_assignments: int
    preserved_future_assignments: int
    effective_minute: int


def assignment_key(assignment: Assignment) -> tuple[str, int]:
    return assignment.seat_id, assignment.start


def validate_previous(scenario: Scenario, previous: Schedule):
    residents = {resident.id for resident in scenario.residents}
    seats = {seat.id for seat in scenario.courtyard.seats}

    start = minutes(scenario.start_time)
    end = minutes(scenario.end_time)
    duration = scenario.session_minutes

    seen_residents = set()
    seen_slots = set()

    for assignment in previous.assignments:
        if assignment.resident_id not in residents:
            raise ValueError("Previous schedule contains an unknown resident")

        if assignment.seat_id not in seats:
            raise ValueError("Previous schedule contains an unknown seat")

        if assignment.resident_id in seen_residents:
            raise ValueError("Previous schedule contains duplicate residents")

        if assignment_key(assignment) in seen_slots:
            raise ValueError("Previous schedule contains duplicate slots")

        if (
            assignment.start < start
            or assignment.end > end
            or assignment.end - assignment.start != duration
            or (assignment.start - start) % duration
        ):
            raise ValueError("Previous schedule has incompatible sessions")

        seen_residents.add(assignment.resident_id)
        seen_slots.add(assignment_key(assignment))

    for item in previous.unassigned:
        if item.resident_id not in residents:
            raise ValueError("Previous schedule contains an unknown resident")

        if item.resident_id in seen_residents:
            raise ValueError("Previous schedule contains duplicate residents")

        seen_residents.add(item.resident_id)

    if seen_residents != residents:
        raise ValueError("Previous schedule does not cover all residents")


def repair_schedule(
    scenario: Scenario,
    previous: Schedule,
    *,
    effective_minute: int | None = None,
    simulation: Simulation | None = None
) -> RepairResult:
    start = minutes(scenario.start_time)
    end = minutes(scenario.end_time)

    if effective_minute is None:
        effective_minute = start

    if (
        not start <= effective_minute <= end
        or (effective_minute - start) % scenario.session_minutes
    ):
        raise ValueError("Changes must take effect at a session boundary")

    validate_previous(scenario, previous)

    frozen = tuple(
        item for item in previous.assignments
        if item.start < effective_minute
    )

    completed = {item.resident_id for item in frozen}

    remaining = [
        resident for resident in scenario.residents
        if resident.id not in completed
    ]

    previous_slots = {
        item.resident_id: assignment_key(item)
        for item in previous.assignments
        if item.start >= effective_minute
    }

    if remaining:
        if simulation is None:
            simulation = simulate(scenario)

        future_simulation = Simulation(
            simulation.frames,
            tuple(
                session for session in simulation.sessions
                if session.start >= effective_minute
            )
        )

        future_scenario = scenario.model_copy(
            update={"residents": remaining}
        )

        revised = optimize_schedule(
            future_scenario,
            future_simulation,
            previous_slots=previous_slots
        )
    else:
        revised = Schedule((), ())

    assignments = tuple(sorted(
        frozen + revised.assignments,
        key=lambda item: (item.start, item.seat_id, item.resident_id)
    ))

    schedule = Schedule(assignments, revised.unassigned)

    before = {
        item.resident_id: item
        for item in previous.assignments
    }

    after = {
        item.resident_id: item
        for item in schedule.assignments
    }

    changes = []
    preserved = 0

    for resident in scenario.residents:
        old = before.get(resident.id)
        new = after.get(resident.id)

        if old is None and new is None:
            continue

        if old is not None and new is not None:
            if assignment_key(old) == assignment_key(new):
                if resident.id not in completed:
                    preserved += 1

                continue

            kind = "moved"
        elif old is None:
            kind = "newly_assigned"
        else:
            kind = "lost_assignment"

        changes.append(ScheduleChange(
            resident.id, kind, old, new
        ))

    return RepairResult(
        schedule=schedule,
        changes=tuple(changes),
        frozen_assignments=len(frozen),
        preserved_future_assignments=preserved,
        effective_minute=effective_minute
    )
