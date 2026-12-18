import json
from time import sleep, perf_counter

import boto3
import requests
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest


REGION = "ap-south-1"

session = boto3.Session(
    profile_name="dhoop",
    region_name=REGION
)

cloudformation = session.client("cloudformation")

stack = cloudformation.describe_stacks(
    StackName="dhoop"
)["Stacks"][0]

outputs = {
    item["OutputKey"]: item["OutputValue"]
    for item in stack["Outputs"]
}

base_url = outputs["ApiUrl"].rstrip("/")

table = session.resource("dynamodb").Table(
    outputs["PlansTableName"]
)


def call(method, path, payload=None, expected=200):
    url = base_url + path

    body = None if payload is None else json.dumps(
        payload, separators=(",", ":")
    ).encode("utf-8")

    headers = {"Content-Type": "application/json"}

    request = AWSRequest(
        method=method,
        url=url,
        data=body,
        headers=headers
    )

    credentials = session.get_credentials().get_frozen_credentials()

    SigV4Auth(
        credentials, "execute-api", REGION
    ).add_auth(request)

    start = perf_counter()

    response = requests.request(
        method,
        url,
        data=body,
        headers=dict(request.headers),
        timeout=25,
        allow_redirects=False
    )

    elapsed = perf_counter() - start

    print(
        f"{method} {path}: "
        f"HTTP {response.status_code}, {elapsed:.3f}s"
    )

    assert response.status_code == expected, response.text[:500]

    sleep(1)

    return response.json()


def main():
    print("\n=== Anonymous access protection ===")

    response = requests.get(
        base_url + "/api/health",
        timeout=15,
        allow_redirects=False
    )

    print("Anonymous HTTP status:", response.status_code)

    assert response.status_code in (401, 403)

    print("\n=== Authenticated cloud API ===")

    health = call("GET", "/api/health")
    assert health["status"] == "ok"

    scenario = call(
        "GET", "/api/scenarios/care_home"
    )

    print("\n=== Generate schedule on AWS Lambda ===")

    plan = call(
        "POST", "/api/plans", scenario, expected=201
    )

    assert plan["metrics"]["residents_assigned"] == 24
    assert plan["metrics"]["wheelchair_served"] == 5
    assert plan["metrics"]["sunlight_minutes"] == 480
    assert plan["version"] == 1

    print("Residents accommodated: 24/24")
    print("Wheelchair users accommodated: 5/5")
    print("Allocated sunlight minutes: 480")

    print("\n=== Verify DynamoDB persistence ===")

    stored = table.get_item(
        Key={"plan_id": plan["plan_id"]},
        ProjectionExpression="#v",
        ExpressionAttributeNames={"#v": "version"},
        ConsistentRead=True
    )["Item"]

    assert int(stored["version"]) == 1

    print("Stored schedule revision: 1")

    print("\n=== Adaptive rescheduling on AWS ===")

    repair_request = {
        "expected_version": 1,
        "effective_minute": 540,
        "change": {
            "kind": "seat_availability",
            "seat_id": "S04",
            "available": False
        }
    }

    path = f"/api/plans/{plan['plan_id']}/repair"

    repaired = call("POST", path, repair_request)

    assert repaired["version"] == 2
    assert repaired["metrics"]["residents_assigned"] == 24
    assert repaired["preserved_future_assignments"] == 21

    assert all(
        item["seat_id"] != "S04"
        for item in repaired["schedule"]["assignments"]
    )

    print("Residents accommodated after closure: 24/24")
    print("Assignments preserved: 21/24")

    stored = table.get_item(
        Key={"plan_id": plan["plan_id"]},
        ProjectionExpression="#v",
        ExpressionAttributeNames={"#v": "version"},
        ConsistentRead=True
    )["Item"]

    assert int(stored["version"]) == 2

    print("Updated database revision: 2")

    print("\n=== Stale update protection ===")

    call("POST", path, repair_request, expected=409)

    print("\nALL LIVE AWS CHECKS PASSED")


if __name__ == "__main__":
    main()
