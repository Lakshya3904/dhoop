from dataclasses import dataclass
from decimal import Decimal

import networkx as nx

from dhoop.models import Resident, Scenario, Seat, minutes
from dhoop.simulation import SeatSession, Simulation, simulate


@dataclass(frozen=True)
class Assignment:
    resident_id: str
    seat_id: str
    start: int
    end: int
    sunlit_minutes: int
    walking_distance: float
    preference_deviation: int | None


@dataclass(frozen=True)
class Unassigned:
    resident_id: str
    reason: str


@dataclass(frozen=True)
class Schedule:
    assignments: tuple[Assignment, ...]
    unassigned: tuple[Unassigned, ...]


def slot_key(session: SeatSession) -> tuple[str, int]:
    return session.seat_id, session.start


def preference_deviation(resident: Resident, start: int) -> int | None:
    if resident.preferred_time is None:
        return None

    return abs(start - minutes(resident.preferred_time))


def distance_cost(seat: Seat) -> int:
    return round(Decimal(str(seat.walking_distance)) * 100)


def candidate_sessions(scenario: Scenario, simulation: Simulation):
    seats = {seat.id: seat for seat in scenario.courtyard.seats}

    available = sorted(
        (
            session for session in simulation.sessions
            if session.fully_sunlit and seats[session.seat_id].available
        ),
        key=lambda session: (session.start, session.seat_id)
    )

    candidates = {}
    reasons = {}

    for resident in scenario.residents:
        within_time = [
            session for session in available
            if session.start >= minutes(resident.available_from)
            and session.end <= minutes(resident.available_until)
        ]

        accessible = [
            session for session in within_time
            if not resident.wheelchair or seats[session.seat_id].accessible
        ]

        reachable = [
            session for session in accessible
            if resident.max_walking_distance is None
            or seats[session.seat_id].walking_distance <= resident.max_walking_distance
        ]

        candidates[resident.id] = reachable

        if not available:
            reason = "no_available_sunlit_sessions"
        elif not within_time:
            reason = "no_sunlit_session_within_availability"
        elif not accessible:
            reason = "no_accessible_session"
        elif not reachable:
            reason = "walking_distance_limit"
        else:
            reason = "capacity_competition"

        reasons[resident.id] = reason

    return candidates, reasons


def make_assignment(
    resident: Resident,
    seat: Seat,
    session: SeatSession
) -> Assignment:
    return Assignment(
        resident_id=resident.id,
        seat_id=seat.id,
        start=session.start,
        end=session.end,
        sunlit_minutes=session.sunlit_minutes,
        walking_distance=seat.walking_distance,
        preference_deviation=preference_deviation(resident, session.start)
    )


def make_schedule(scenario, selected, reasons):
    seats = {seat.id: seat for seat in scenario.courtyard.seats}

    assignments = []
    unassigned = []

    for resident in scenario.residents:
        session = selected.get(resident.id)

        if session is None:
            unassigned.append(Unassigned(
                resident.id, reasons[resident.id]
            ))
        else:
            assignments.append(make_assignment(
                resident, seats[session.seat_id], session
            ))

    assignments.sort(
        key=lambda item: (item.start, item.seat_id, item.resident_id)
    )

    return Schedule(tuple(assignments), tuple(unassigned))


def cost_components(resident, seat, session, choice_count):
    return (
        int(not resident.wheelchair),
        choice_count,
        preference_deviation(resident, session.start) or 0,
        distance_cost(seat)
    )


def encode_cost(parts, bounds, resident_count):
    cost = 0

    for value, bound in zip(parts, bounds):
        cost = cost * (resident_count * bound + 1) + value

    return cost


def optimize_schedule(
    scenario: Scenario,
    simulation: Simulation | None = None,
    *,
    previous_slots: dict[str, tuple[str, int]] | None = None
) -> Schedule:
    if simulation is None:
        simulation = simulate(scenario)

    candidates, reasons = candidate_sessions(scenario, simulation)

    seats = {seat.id: seat for seat in scenario.courtyard.seats}
    residents = sorted(scenario.residents, key=lambda item: item.id)

    edges = []

    for resident in residents:
        choices = candidates[resident.id]

        for session in choices:
            parts = cost_components(
                resident,
                seats[session.seat_id],
                session,
                len(choices)
            )

            if previous_slots is not None:
                changed = int(
                    previous_slots.get(resident.id) != slot_key(session)
                )
                parts = parts[:1] + (changed,) + parts[1:]

            edges.append((resident.id, session, parts))

    if not edges:
        return make_schedule(scenario, {}, reasons)

    bounds = tuple(
        max(column) for column in zip(
            *(parts for _, _, parts in edges)
        )
    )

    graph = nx.DiGraph()

    source = ("source",)
    sink = ("sink",)

    graph.add_nodes_from([source, sink])

    for resident in residents:
        node = ("resident", resident.id)
        graph.add_edge(source, node, capacity=1, weight=0)

    for resident_id, session, parts in edges:
        resident_node = ("resident", resident_id)
        seat_node = ("slot", session.seat_id, session.start)

        graph.add_edge(
            resident_node,
            seat_node,
            capacity=1,
            weight=encode_cost(parts, bounds, len(residents))
        )

        graph.add_edge(seat_node, sink, capacity=1, weight=0)

    flow = nx.max_flow_min_cost(graph, source, sink)

    selected = {}

    for resident_id, session, _ in edges:
        resident_node = ("resident", resident_id)
        seat_node = ("slot", session.seat_id, session.start)

        if flow[resident_node].get(seat_node, 0):
            selected[resident_id] = session

    return make_schedule(scenario, selected, reasons)
