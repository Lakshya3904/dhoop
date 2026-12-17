from fastapi.testclient import TestClient
import pytest

from dhoop.api import create_app


@pytest.fixture
def client():
    with TestClient(create_app()) as test_client:
        yield test_client


def load_scenario(client, scenario_id="care_home"):
    response = client.get(f"/api/scenarios/{scenario_id}")

    assert response.status_code == 200

    return response.json()


def create_plan(client, scenario_id="care_home"):
    scenario = load_scenario(client, scenario_id)

    response = client.post("/api/plans", json=scenario)

    assert response.status_code == 201, response.text

    return response.json()


def closure(seat_id, version=1, cutoff=540):
    return {
        "expected_version": version,
        "effective_minute": cutoff,
        "change": {
            "kind": "seat_availability",
            "seat_id": seat_id,
            "available": False
        }
    }


def test_health(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_scenario_list(client):
    response = client.get("/api/scenarios")

    assert response.status_code == 200

    assert {item["id"] for item in response.json()} == {
        "small", "care_home", "large", "constrained"
    }


def test_unknown_scenario(client):
    assert client.get("/api/scenarios/unknown").status_code == 404


def test_complete_plan(client):
    result = create_plan(client)

    assert result["version"] == 1
    assert len(result["frames"]) == 181
    assert len(result["sessions"]) == 90

    assert result["metrics"]["residents_assigned"] == 24
    assert result["metrics"]["wheelchair_served"] == 5
    assert result["metrics"]["sunlight_minutes"] == 480

    assert result["baseline"]["metrics"]["residents_assigned"] == 22

    slots = [
        (item["seat_id"], item["start"])
        for item in result["schedule"]["assignments"]
    ]

    assert len(slots) == len(set(slots))


def test_invalid_scenario(client):
    scenario = load_scenario(client)
    scenario["location"]["latitude"] = 200

    assert client.post("/api/plans", json=scenario).status_code == 422


def test_timezone_aware_resident_time_rejected(client):
    scenario = load_scenario(client)
    scenario["residents"][0]["available_from"] = "09:00:00+05:30"

    assert client.post("/api/plans", json=scenario).status_code == 422


def test_non_synthetic_scenario_rejected(client):
    scenario = load_scenario(client)
    scenario["synthetic"] = False

    assert client.post("/api/plans", json=scenario).status_code == 422


def test_workload_limit(client):
    scenario = load_scenario(client)
    scenario["end_time"] = "15:00"

    assert client.post("/api/plans", json=scenario).status_code == 422


def test_repair_after_closure(client):
    plan = create_plan(client)
    closed = plan["schedule"]["assignments"][0]["seat_id"]

    response = client.post(
        f"/api/plans/{plan['plan_id']}/repair",
        json=closure(closed)
    )

    assert response.status_code == 200

    repaired = response.json()

    assert repaired["version"] == 2
    assert repaired["metrics"]["residents_assigned"] == 24
    assert repaired["changes"]

    assert all(
        item["seat_id"] != closed
        for item in repaired["schedule"]["assignments"]
    )


def test_stale_version_rejected(client):
    plan = create_plan(client)
    url = f"/api/plans/{plan['plan_id']}/repair"
    request = closure("S04")

    assert client.post(url, json=request).status_code == 200
    assert client.post(url, json=request).status_code == 409


def test_unknown_plan(client):
    response = client.post(
        "/api/plans/unknown/repair",
        json=closure("S04")
    )

    assert response.status_code == 404


def test_unknown_seat(client):
    plan = create_plan(client)

    response = client.post(
        f"/api/plans/{plan['plan_id']}/repair",
        json=closure("unknown")
    )

    assert response.status_code == 404


def test_invalid_cutoff(client):
    plan = create_plan(client)

    response = client.post(
        f"/api/plans/{plan['plan_id']}/repair",
        json=closure("S04", cutoff=545)
    )

    assert response.status_code == 422


def test_history_cannot_be_rewritten(client):
    plan = create_plan(client)

    previous = {
        item["resident_id"]: item
        for item in plan["schedule"]["assignments"]
        if item["start"] < 600
    }

    assert previous

    url = f"/api/plans/{plan['plan_id']}/repair"

    closed = next(iter(previous.values()))["seat_id"]

    response = client.post(
        url, json=closure(closed, cutoff=600)
    )

    assert response.status_code == 200

    repaired = response.json()

    assert repaired["frozen_assignments"] == len(previous)

    current = {
        item["resident_id"]: item
        for item in repaired["schedule"]["assignments"]
    }

    for resident_id, assignment in previous.items():
        assert current[resident_id] == assignment

    response = client.post(
        url, json=closure("S07", version=2, cutoff=540)
    )

    assert response.status_code == 409


def test_client_cannot_supply_previous_schedule(client):
    plan = create_plan(client)

    request = closure("S04")
    request["previous_schedule"] = {"assignments": []}

    response = client.post(
        f"/api/plans/{plan['plan_id']}/repair",
        json=request
    )

    assert response.status_code == 422


def test_late_arrival(client):
    plan = create_plan(client)

    response = client.post(
        f"/api/plans/{plan['plan_id']}/repair",
        json={
            "expected_version": 1,
            "effective_minute": 540,
            "change": {
                "kind": "late_arrival",
                "resident_id": "R001",
                "available_from": "09:40"
            }
        }
    )

    assert response.status_code == 200

    result = response.json()

    assignments = [
        item for item in result["schedule"]["assignments"]
        if item["resident_id"] == "R001"
    ]

    assert all(item["start"] >= 580 for item in assignments)


def test_independent_plans(client):
    first = create_plan(client)
    second = create_plan(client)

    assert first["plan_id"] != second["plan_id"]

    response = client.post(
        f"/api/plans/{first['plan_id']}/repair",
        json=closure("S04")
    )

    assert response.status_code == 200

    response = client.post(
        f"/api/plans/{second['plan_id']}/repair",
        json=closure("S07")
    )

    assert response.status_code == 200
