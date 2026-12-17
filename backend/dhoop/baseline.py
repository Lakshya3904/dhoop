from dhoop.models import Scenario
from dhoop.scheduler import candidate_sessions, make_schedule, slot_key
from dhoop.simulation import Simulation, simulate


def first_come_schedule(
    scenario: Scenario,
    simulation: Simulation | None = None
):
    if simulation is None:
        simulation = simulate(scenario)

    candidates, reasons = candidate_sessions(scenario, simulation)

    seats = {seat.id: seat for seat in scenario.courtyard.seats}

    selected = {}
    occupied = set()

    for resident in scenario.residents:
        choices = sorted(
            candidates[resident.id],
            key=lambda session: (
                session.start,
                seats[session.seat_id].walking_distance,
                session.seat_id
            )
        )

        for session in choices:
            key = slot_key(session)

            if key not in occupied:
                selected[resident.id] = session
                occupied.add(key)
                break

    return make_schedule(scenario, selected, reasons)
