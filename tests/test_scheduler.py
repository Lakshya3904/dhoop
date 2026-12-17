from datetime import time
from itertools import product
from pathlib import Path
from random import Random

import pytest

from dhoop.baseline import first_come_schedule
from dhoop.models import Scenario
from dhoop.scheduler import optimize_schedule
from dhoop.simulation import SeatSession, Simulation, simulate


DATA = Path(__file__).resolve().parents[1] / "data"


def load_scenario(name):
    return Scenario.model_validate_json(
        (DATA / f"{name}.json").read_text()
    )


def minute(value):
    return value.hour * 60 + value.minute


def check_constraints(scenario, simulation, schedule):
    seats = {seat.id: seat for seat in scenario.courtyard.seats}
    residents = {resident.id: resident for resident in scenario.residents}

    eligible = {
        (session.seat_id, session.start, session.end)
        for session in simulation.sessions
        if session.fully_sunlit
    }

    used_residents = set()
    used_slots = set()

    for assignment in schedule.assignments:
        resident = residents[assignment.resident_id]
        seat = seats[assignment.seat_id]

        slot = assignment.seat_id, assignment.start

        assert resident.id not in used_residents
        assert slot not in used_slots

        used_residents.add(resident.id)
        used_slots.add(slot)

        assert seat.available
        assert not resident.wheelchair or seat.accessible

        if resident.max_walking_distance is not None:
            assert seat.walking_distance <= resident.max_walking_distance

        assert assignment.start >= minute(resident.available_from)
        assert assignment.end <= minute(resident.available_until)
        assert assignment.end - assignment.start == scenario.session_minutes
        assert assignment.sunlit_minutes == scenario.session_minutes

        assert (
            assignment.seat_id, assignment.start, assignment.end
        ) in eligible

    missing = [item.resident_id for item in schedule.unassigned]

    assert len(missing) == len(set(missing))
    assert not used_residents.intersection(missing)
    assert used_residents.union(missing) == set(residents)


@pytest.mark.parametrize("name", [
    "small", "care_home", "large", "constrained"
])
def test_real_scenario_constraints(name):
    scenario = load_scenario(name)
    simulation = simulate(scenario)

    optimized = optimize_schedule(scenario, simulation)
    baseline = first_come_schedule(scenario, simulation)

    check_constraints(scenario, simulation, optimized)
    check_constraints(scenario, simulation, baseline)

    assert len(optimized.assignments) >= len(baseline.assignments)


def test_restricted_scenario_explains_walking_limit():
    scenario = load_scenario("constrained")
    result = optimize_schedule(scenario)

    wheelchair_users = {
        resident.id for resident in scenario.residents
        if resident.wheelchair
    }

    missing = {
        item.resident_id: item.reason
        for item in result.unassigned
    }

    assert all(
        missing.get(resident_id) == "walking_distance_limit"
        for resident_id in wheelchair_users
    )


def test_all_seats_closed():
    scenario = load_scenario("care_home")

    for seat in scenario.courtyard.seats:
        seat.available = False

    result = optimize_schedule(scenario)

    assert not result.assignments
    assert len(result.unassigned) == len(scenario.residents)

    assert all(
        item.reason == "no_available_sunlit_sessions"
        for item in result.unassigned
    )


def test_deterministic_scheduling():
    scenario = load_scenario("care_home")
    simulation = simulate(scenario)

    assert optimize_schedule(scenario, simulation) == optimize_schedule(
        scenario, simulation
    )


def tiny_scenario():
    scenario = load_scenario("small")

    scenario.courtyard.obstacles = []
    scenario.courtyard.seats = scenario.courtyard.seats[:2]
    scenario.residents = scenario.residents[:2]

    scenario.end_time = time(9, 20)

    first, second = scenario.courtyard.seats

    first.accessible = True
    second.accessible = False

    first.walking_distance = 5
    second.walking_distance = 5

    for resident in scenario.residents:
        resident.available_from = time(9)
        resident.available_until = time(9, 20)
        resident.preferred_time = None
        resident.max_walking_distance = None

    scenario.residents[0].wheelchair = False
    scenario.residents[1].wheelchair = True

    simulation = Simulation((), tuple(
        SeatSession(seat.id, 540, 560, 20)
        for seat in scenario.courtyard.seats
    ))

    return scenario, simulation


def test_optimizer_avoids_greedy_trap():
    scenario, simulation = tiny_scenario()

    baseline = first_come_schedule(scenario, simulation)
    optimized = optimize_schedule(scenario, simulation)

    assert len(baseline.assignments) == 1
    assert len(optimized.assignments) == 2

    check_constraints(scenario, simulation, optimized)


def test_accessibility_priority_during_scarcity():
    scenario, simulation = tiny_scenario()

    scenario.courtyard.seats[1].available = False

    result = optimize_schedule(scenario, simulation)

    assert len(result.assignments) == 1
    assert result.assignments[0].resident_id == scenario.residents[1].id


def test_preferred_start_time():
    scenario, _ = tiny_scenario()

    scenario.residents = scenario.residents[:1]
    scenario.end_time = time(9, 40)

    resident = scenario.residents[0]
    resident.available_until = time(9, 40)
    resident.preferred_time = time(9, 20)

    seat = scenario.courtyard.seats[0]

    simulation = Simulation((), (
        SeatSession(seat.id, 540, 560, 20),
        SeatSession(seat.id, 560, 580, 20)
    ))

    result = optimize_schedule(scenario, simulation)

    assert result.assignments[0].start == 560
    assert result.assignments[0].preference_deviation == 0


def independent_choices(resident, seats, sessions):
    return [
        session for session in sessions
        if session.sunlit_minutes == session.end - session.start
        and seats[session.seat_id].available
        and minute(resident.available_from) <= session.start
        and session.end <= minute(resident.available_until)
        and (
            not resident.wheelchair
            or seats[session.seat_id].accessible
        )
        and (
            resident.max_walking_distance is None
            or seats[session.seat_id].walking_distance
            <= resident.max_walking_distance
        )
    ]


def objective(residents, seats, choices, selection):
    count = wheelchair = scarcity = preference = distance = 0

    for resident, session in zip(residents, selection):
        if session is None:
            continue

        count += 1
        wheelchair += int(resident.wheelchair)
        scarcity += len(choices[resident.id])

        if resident.preferred_time is not None:
            preference += abs(
                session.start - minute(resident.preferred_time)
            )

        distance += round(
            seats[session.seat_id].walking_distance * 100
        )

    return count, wheelchair, -scarcity, -preference, -distance


def test_optimizer_matches_exhaustive_search():
    rng = Random(2026)

    for _ in range(40):
        scenario = load_scenario("small")

        scenario.courtyard.seats = scenario.courtyard.seats[:2]
        scenario.residents = scenario.residents[:3]
        scenario.end_time = time(9, 40)

        seats = {seat.id: seat for seat in scenario.courtyard.seats}

        for seat in seats.values():
            seat.accessible = rng.choice([True, False])
            seat.available = rng.choice([True, True, False])
            seat.walking_distance = rng.choice([5, 10, 20])

        for resident in scenario.residents:
            resident.wheelchair = rng.choice([True, False])
            resident.max_walking_distance = rng.choice([None, 10, 20])

            start = rng.choice([540, 560])
            end = rng.choice([560, 580]) if start == 540 else 580

            resident.available_from = time(start // 60, start % 60)
            resident.available_until = time(end // 60, end % 60)

            resident.preferred_time = rng.choice([
                None, resident.available_from
            ])

        sessions = tuple(
            SeatSession(
                seat.id, start, start + 20,
                rng.choice([10, 20, 20])
            )
            for seat in seats.values()
            for start in (540, 560)
        )

        simulation = Simulation((), sessions)

        choices = {
            resident.id: independent_choices(
                resident, seats, sessions
            )
            for resident in scenario.residents
        }

        scores = []

        for selection in product(*[
            [None] + choices[resident.id]
            for resident in scenario.residents
        ]):
            occupied = [
                (session.seat_id, session.start)
                for session in selection
                if session is not None
            ]

            if len(occupied) != len(set(occupied)):
                continue

            scores.append(objective(
                scenario.residents, seats, choices, selection
            ))

        result = optimize_schedule(scenario, simulation)
        check_constraints(scenario, simulation, result)

        assigned = {
            assignment.resident_id: assignment
            for assignment in result.assignments
        }

        lookup = {
            (session.seat_id, session.start): session
            for session in sessions
        }

        actual = []

        for resident in scenario.residents:
            assignment = assigned.get(resident.id)

            actual.append(
                None if assignment is None else lookup[
                    assignment.seat_id, assignment.start
                ]
            )

        assert objective(
            scenario.residents, seats, choices, actual
        ) == max(scores)
