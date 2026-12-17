from dataclasses import asdict
from datetime import time
from pathlib import Path
from secrets import token_urlsafe
from time import time as timestamp
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import Field

from dhoop.baseline import first_come_schedule
from dhoop.metrics import schedule_metrics
from dhoop.models import Model, Scenario, minutes
from dhoop.rescheduling import repair_schedule
from dhoop.scheduler import optimize_schedule
from dhoop.simulation import simulate
from dhoop.store import MemoryPlanStore, Plan, PlanStore


DATA = Path(__file__).resolve().parents[2] / "data"

SCENARIOS = ("small", "care_home", "constrained", "large")


class SeatChange(Model):
    kind: Literal["seat_availability"]
    seat_id: str
    available: bool


class LateArrival(Model):
    kind: Literal["late_arrival"]
    resident_id: str
    available_from: time


class RepairRequest(Model):
    expected_version: int = Field(ge=1)
    effective_minute: int = Field(ge=0, le=1439)
    change: SeatChange | LateArrival


def load_scenario(scenario_id: str) -> Scenario:
    if scenario_id not in SCENARIOS:
        raise HTTPException(404, "Scenario not found")

    return Scenario.model_validate_json(
        (DATA / f"{scenario_id}.json").read_text()
    )


def validate_workload(scenario: Scenario):
    if not scenario.synthetic:
        raise HTTPException(422, "This demo accepts synthetic scenarios only")

    duration = minutes(scenario.end_time) - minutes(scenario.start_time)

    if duration > 240:
        raise HTTPException(422, "Planning window cannot exceed four hours")

    if len(scenario.residents) > 100:
        raise HTTPException(422, "Maximum of 100 residents")

    if len(scenario.courtyard.seats) > 30:
        raise HTTPException(422, "Maximum of 30 seats")

    if len(scenario.courtyard.obstacles) > 20:
        raise HTTPException(422, "Maximum of 20 obstacles")

    if any(seat.walking_distance > 10000 for seat in scenario.courtyard.seats):
        raise HTTPException(422, "Walking distance exceeds supported limit")

    if any(obstacle.height > 500 for obstacle in scenario.courtyard.obstacles):
        raise HTTPException(422, "Obstacle height exceeds supported limit")


def serialize_plan(plan_id: str, plan: Plan) -> dict:
    return {
        "plan_id": plan_id,
        "version": plan.version,
        "effective_minute": plan.effective_minute,
        "scenario": plan.scenario.model_dump(mode="json"),
        "schedule": asdict(plan.schedule),
        "metrics": schedule_metrics(plan.scenario, plan.schedule)
    }


def create_app(store: PlanStore | None = None) -> FastAPI:
    app = FastAPI(
        title="Dhoop API",
        description="Winter sunlight simulation and accessible scheduling",
        version="0.1.0"
    )

    store = store if store is not None else MemoryPlanStore()

    @app.get("/api/health")
    def health():
        return {"status": "ok", "service": "dhoop"}

    @app.get("/api/scenarios")
    def scenarios():
        result = []

        for scenario_id in SCENARIOS:
            scenario = load_scenario(scenario_id)

            result.append({
                "id": scenario.id,
                "name": scenario.name,
                "residents": len(scenario.residents),
                "seats": len(scenario.courtyard.seats),
                "synthetic": scenario.synthetic
            })

        return result

    @app.get("/api/scenarios/{scenario_id}")
    def scenario_detail(scenario_id: str):
        return load_scenario(scenario_id)

    @app.post("/api/plans", status_code=201)
    def create_plan(scenario: Scenario):
        validate_workload(scenario)

        try:
            simulation = simulate(scenario)
            optimized = optimize_schedule(scenario, simulation)
            baseline = first_come_schedule(scenario, simulation)
        except ValueError as error:
            raise HTTPException(422, str(error)) from error

        plan_id = token_urlsafe(24)

        plan = Plan(
            scenario=scenario,
            schedule=optimized,
            version=1,
            effective_minute=minutes(scenario.start_time),
            expires_at=int(timestamp()) + 86400
        )

        try:
            store.create(plan_id, plan)
        except OverflowError as error:
            raise HTTPException(503, str(error)) from error

        response = serialize_plan(plan_id, plan)

        response["baseline"] = {
            "schedule": asdict(baseline),
            "metrics": schedule_metrics(scenario, baseline)
        }

        response["frames"] = [
            {
                "minute": frame.minute,
                "azimuth": frame.sun.azimuth,
                "elevation": frame.sun.elevation,
                "daylight": frame.sun.daylight,
                "shadows": frame.shadows,
                "sunlit_seats": sorted(frame.sunlit_seats)
            }
            for frame in simulation.frames
        ]

        response["sessions"] = [
            {
                **asdict(session),
                "fully_sunlit": session.fully_sunlit
            }
            for session in simulation.sessions
        ]

        return response

    @app.post("/api/plans/{plan_id}/repair")
    def repair(plan_id: str, request: RepairRequest):
        current = store.get(plan_id)

        if current is None:
            raise HTTPException(404, "Plan not found or expired")

        if current.version != request.expected_version:
            raise HTTPException(409, "Schedule version is outdated")

        if request.effective_minute < current.effective_minute:
            raise HTTPException(409, "Cannot move the planning cutoff backwards")

        scenario = current.scenario.model_copy(deep=True)
        change = request.change

        if isinstance(change, SeatChange):
            seat = next(
                (item for item in scenario.courtyard.seats
                 if item.id == change.seat_id),
                None
            )

            if seat is None:
                raise HTTPException(404, "Seat not found")

            seat.available = change.available

        else:
            resident = next(
                (item for item in scenario.residents
                 if item.id == change.resident_id),
                None
            )

            if resident is None:
                raise HTTPException(404, "Resident not found")

            if any(
                item.resident_id == resident.id
                and item.start < request.effective_minute
                for item in current.schedule.assignments
            ):
                raise HTTPException(409, "Resident has a historical assignment")

            arrival = change.available_from

            if arrival.tzinfo is not None or arrival.second or arrival.microsecond:
                raise HTTPException(422, "Use local times with minute precision")

            if (
                arrival < resident.available_from
                or arrival >= resident.available_until
                or minutes(arrival) < request.effective_minute
            ):
                raise HTTPException(422, "Invalid revised arrival time")

            resident.available_from = arrival

            if resident.preferred_time is not None:
                if resident.preferred_time < arrival:
                    resident.preferred_time = arrival

        try:
            scenario = Scenario.model_validate(scenario.model_dump())

            result = repair_schedule(
                scenario,
                current.schedule,
                effective_minute=request.effective_minute
            )
        except ValueError as error:
            raise HTTPException(422, str(error)) from error

        updated = Plan(
            scenario=scenario,
            schedule=result.schedule,
            version=current.version + 1,
            effective_minute=result.effective_minute,
            expires_at=current.expires_at
        )

        if not store.replace(plan_id, current.version, updated):
            raise HTTPException(409, "Schedule changed during this request")

        response = serialize_plan(plan_id, updated)

        response.update({
            "changes": [asdict(item) for item in result.changes],
            "frozen_assignments": result.frozen_assignments,
            "preserved_future_assignments": result.preserved_future_assignments
        })

        return response

    return app


app = create_app()
