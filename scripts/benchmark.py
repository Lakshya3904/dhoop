from pathlib import Path
from statistics import median
from time import perf_counter
import platform

from fastapi.testclient import TestClient

from dhoop.api import create_app
from dhoop.models import Scenario
from dhoop.scheduler import optimize_schedule
from dhoop.simulation import simulate


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
REPEATS = 7


def timed(function, scenario):
    function(scenario)
    times = []

    for _ in range(REPEATS):
        start = perf_counter()
        function(scenario)
        times.append((perf_counter() - start) * 1000)

    return median(times)


def create_plan(client, scenario):
    response = client.post("/api/plans", json=scenario)
    response.raise_for_status()
    return response.json()


def assignment_key(assignment):
    return (
        assignment["resident_id"],
        assignment["seat_id"],
        assignment["start"],
        assignment["end"]
    )


def benchmark_scenarios(client):
    results = []

    for name in ("small", "care_home", "constrained", "large"):
        scenario = Scenario.model_validate_json(
            (DATA / f"{name}.json").read_text()
        )

        plan = create_plan(
            client, scenario.model_dump(mode="json")
        )

        baseline = plan["baseline"]["metrics"]
        optimized = plan["metrics"]

        simulation_time = timed(simulate, scenario)
        optimization_time = timed(optimize_schedule, scenario)

        results.append({
            "name": name,
            "baseline": baseline,
            "optimized": optimized,
            "simulation_ms": simulation_time,
            "optimization_ms": optimization_time
        })

    return results


def benchmark_repairs(client):
    scenario = Scenario.model_validate_json(
        (DATA / "care_home.json").read_text()
    ).model_dump(mode="json")

    original = create_plan(client, scenario)

    occupied = sorted({
        entry["seat_id"]
        for entry in original["schedule"]["assignments"]
    })

    results = []

    for seat in occupied:
        plan = create_plan(client, scenario)

        original_keys = {
            assignment_key(entry)
            for entry in plan["schedule"]["assignments"]
        }

        start = perf_counter()

        response = client.post(
            f"/api/plans/{plan['plan_id']}/repair",
            json={
                "expected_version": plan["version"],
                "effective_minute": 540,
                "change": {
                    "kind": "seat_availability",
                    "seat_id": seat,
                    "available": False
                }
            }
        )

        repair_ms = (perf_counter() - start) * 1000

        response.raise_for_status()
        repaired = response.json()

        revised = Scenario.model_validate(repaired["scenario"])
        fresh = optimize_schedule(revised)

        fresh_keys = {
            (a.resident_id, a.seat_id, a.start, a.end)
            for a in fresh.assignments
        }

        repaired_keys = {
            assignment_key(entry)
            for entry in repaired["schedule"]["assignments"]
        }

        fresh_preserved = len(original_keys & fresh_keys)
        repair_preserved = len(original_keys & repaired_keys)

        assert repair_preserved == repaired["preserved_future_assignments"]

        results.append({
            "seat": seat,
            "fresh_assigned": len(fresh.assignments),
            "repair_assigned": repaired["metrics"]["residents_assigned"],
            "fresh_preserved": fresh_preserved,
            "repair_preserved": repair_preserved,
            "repair_ms": repair_ms
        })

    return results


def write_report(scenarios, repairs):
    lines = [
        "# Dhoop Benchmark Report",
        "",
        "## Methodology",
        "",
        "All experiments use the bundled synthetic scenarios.",
        "Both allocation methods receive identical starting inputs.",
        "The baseline is first-come-first-served allocation.",
        "Dhoop uses minimum-cost maximum-flow optimisation.",
        "",
        f"Python version: {platform.python_version()}",
        "",
        f"Simulation and optimisation timings are medians of {REPEATS} runs",
        "after one warm-up. Optimisation is timed using its default",
        "scenario-only interface.",
        "Repair timings are single local API request measurements.",
        "All measurements are local and exclude AWS network latency.",
        "",
        "## Allocation results",
        "",
        "| Scenario | Residents | FCFS served | Dhoop served | FCFS wheelchair | Dhoop wheelchair |",
        "|---|---:|---:|---:|---:|---:|"
    ]

    for row in scenarios:
        b, o = row["baseline"], row["optimized"]

        lines.append(
            f"| {row['name']} | {o['residents_total']} | "
            f"{b['residents_assigned']} | {o['residents_assigned']} | "
            f"{b['wheelchair_served']}/{b['wheelchair_total']} | "
            f"{o['wheelchair_served']}/{o['wheelchair_total']} |"
        )

    lines += [
        "",
        "## Sunlight and resident preferences",
        "",
        "| Scenario | FCFS sunlight (min) | Dhoop sunlight (min) | FCFS exact starts | Dhoop exact starts | FCFS deviation (min) | Dhoop deviation (min) |",
        "|---|---:|---:|---:|---:|---:|---:|"
    ]

    for row in scenarios:
        b, o = row["baseline"], row["optimized"]

        lines.append(
            f"| {row['name']} | "
            f"{b['sunlight_minutes']} | {o['sunlight_minutes']} | "
            f"{b['exact_preferred_starts']} | "
            f"{o['exact_preferred_starts']} | "
            f"{b['preference_deviation_minutes']} | "
            f"{o['preference_deviation_minutes']} |"
        )

    lines += [
        "",
        "## Local performance",
        "",
        "| Scenario | Simulation (ms) | Optimisation call (ms) |",
        "|---|---:|---:|"
    ]

    for row in scenarios:
        lines.append(
            f"| {row['name']} | "
            f"{row['simulation_ms']:.2f} | "
            f"{row['optimization_ms']:.2f} |"
        )

    lines += [
        "",
        "## Adaptive rescheduling",
        "",
        "Each initially occupied seat is closed independently at 09:00.",
        "Fresh optimisation and adaptive repair receive the same revised scenario.",
        "An appointment is preserved only when its resident, seat, start and end remain identical.",
        "",
        "| Closed seat | Fresh served | Repair served | Fresh preserved | Repair preserved | Repair API (ms) |",
        "|---|---:|---:|---:|---:|---:|"
    ]

    for row in repairs:
        lines.append(
            f"| {row['seat']} | "
            f"{row['fresh_assigned']} | {row['repair_assigned']} | "
            f"{row['fresh_preserved']} | {row['repair_preserved']} | "
            f"{row['repair_ms']:.2f} |"
        )

    lines += [
        "",
        "## Limitations",
        "",
        "These are synthetic engineering benchmarks, not clinical trials.",
        "Sunlight estimates describe geometric direct-sunlight potential.",
        "Cloud cover, medical requirements and real-world care outcomes are not modelled.",
        "Preference deviation is summed over assigned residents with preferences;",
        "the assigned populations can differ between allocation methods.",
        "Runtime depends on the machine and software environment.",
        ""
    ]

    report = "\n".join(lines)

    (ROOT / "docs/benchmarks.md").write_text(report)
    print(report)


if __name__ == "__main__":
    with TestClient(create_app()) as client:
        scenarios = benchmark_scenarios(client)
        repairs = benchmark_repairs(client)

    write_report(scenarios, repairs)
