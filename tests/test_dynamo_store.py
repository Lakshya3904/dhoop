from dataclasses import replace
from pathlib import Path
from time import time

import boto3
import pytest
from fastapi.testclient import TestClient
from moto import mock_aws

from dhoop.api import create_app
from dhoop.dynamo_store import DynamoPlanStore
from dhoop.models import Scenario
from dhoop.scheduler import optimize_schedule
from dhoop.store import Plan


DATA = Path(__file__).resolve().parents[1] / "data"


@pytest.fixture
def store(monkeypatch):
    monkeypatch.delenv("AWS_PROFILE", raising=False)
    monkeypatch.delenv("AWS_DEFAULT_PROFILE", raising=False)
    monkeypatch.setenv("AWS_DEFAULT_REGION", "ap-south-1")

    with mock_aws():
        boto3.resource("dynamodb").create_table(
            TableName="dhoop-plans",
            KeySchema=[
                {"AttributeName": "plan_id", "KeyType": "HASH"}
            ],
            AttributeDefinitions=[
                {"AttributeName": "plan_id", "AttributeType": "S"}
            ],
            BillingMode="PROVISIONED",
            ProvisionedThroughput={
                "ReadCapacityUnits": 5,
                "WriteCapacityUnits": 25
            }
        )

        yield DynamoPlanStore("dhoop-plans")


def make_plan(name="care_home"):
    scenario = Scenario.model_validate_json(
        (DATA / f"{name}.json").read_text()
    )

    return Plan(
        scenario=scenario,
        schedule=optimize_schedule(scenario),
        version=1,
        effective_minute=540,
        expires_at=int(time()) + 3600
    )


@pytest.mark.parametrize("name", [
    "small", "care_home", "large", "constrained"
])
def test_round_trip(store, name):
    plan = make_plan(name)

    store.create("plan", plan)

    another = DynamoPlanStore("dhoop-plans")

    assert another.get("plan") == plan
    assert len(store.encode("plan", plan)["payload"]) <= 20_000


def test_duplicate_creation_rejected(store):
    plan = make_plan()

    store.create("plan", plan)

    with pytest.raises(ValueError, match="already exists"):
        store.create("plan", plan)


def test_atomic_version_control(store):
    original = make_plan()

    store.create("plan", original)

    updated = replace(original, version=2)

    assert store.replace("plan", 1, updated)
    assert not store.replace("plan", 1, updated)
    assert store.get("plan") == updated


def test_missing_plan(store):
    assert store.get("missing") is None
    assert not store.replace("missing", 1, make_plan())


def test_expired_plan(store):
    expired = replace(
        make_plan(), expires_at=int(time()) - 1
    )

    store.create("expired", expired)

    assert store.get("expired") is None
    assert not store.replace("expired", 1, expired)


def test_api_persistence_across_instances(store):
    with TestClient(create_app(store)) as first:
        scenario = first.get("/api/scenarios/care_home").json()

        response = first.post("/api/plans", json=scenario)

        assert response.status_code == 201

        plan = response.json()

    another = DynamoPlanStore("dhoop-plans")

    with TestClient(create_app(another)) as second:
        request = {
            "expected_version": 1,
            "effective_minute": 540,
            "change": {
                "kind": "seat_availability",
                "seat_id": "S04",
                "available": False
            }
        }

        url = f"/api/plans/{plan['plan_id']}/repair"

        response = second.post(url, json=request)

        assert response.status_code == 200

        result = response.json()

        assert result["version"] == 2
        assert result["metrics"]["residents_assigned"] == 24
        assert result["preserved_future_assignments"] == 21

        assert second.post(url, json=request).status_code == 409
