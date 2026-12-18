import gzip
import json
from dataclasses import asdict
from time import time

import boto3
from botocore.exceptions import ClientError

from dhoop.models import Scenario
from dhoop.scheduler import Assignment, Schedule, Unassigned
from dhoop.store import Plan


class DynamoPlanStore:
    def __init__(self, table_name: str):
        self.table = boto3.resource("dynamodb").Table(table_name)

    def encode(self, plan_id: str, plan: Plan) -> dict:
        raw = json.dumps({
            "scenario": plan.scenario.model_dump(mode="json"),
            "schedule": asdict(plan.schedule),
            "effective_minute": plan.effective_minute
        }, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

        payload = gzip.compress(raw, mtime=0)

        if len(payload) > 20_000:
            raise OverflowError("Plan exceeds supported storage size")

        return {
            "plan_id": plan_id,
            "version": plan.version,
            "expires_at": plan.expires_at,
            "payload": payload
        }

    def decode(self, item: dict) -> Plan:
        payload = json.loads(
            gzip.decompress(bytes(item["payload"]))
        )

        schedule = payload["schedule"]

        return Plan(
            scenario=Scenario.model_validate(payload["scenario"]),
            schedule=Schedule(
                tuple(
                    Assignment(**entry)
                    for entry in schedule["assignments"]
                ),
                tuple(
                    Unassigned(**entry)
                    for entry in schedule["unassigned"]
                )
            ),
            version=int(item["version"]),
            effective_minute=payload["effective_minute"],
            expires_at=int(item["expires_at"])
        )

    def create(self, plan_id: str, plan: Plan) -> None:
        try:
            self.table.put_item(
                Item=self.encode(plan_id, plan),
                ConditionExpression="attribute_not_exists(plan_id)"
            )
        except ClientError as error:
            if error.response["Error"]["Code"] == "ConditionalCheckFailedException":
                raise ValueError("Plan ID already exists") from error
            raise

    def get(self, plan_id: str) -> Plan | None:
        response = self.table.get_item(
            Key={"plan_id": plan_id},
            ConsistentRead=True
        )

        item = response.get("Item")

        if item is None or int(item["expires_at"]) <= time():
            return None

        return self.decode(item)

    def replace(
        self, plan_id: str, expected_version: int, plan: Plan
    ) -> bool:
        try:
            self.table.put_item(
                Item=self.encode(plan_id, plan),
                ConditionExpression="#v = :expected AND #expiry > :now",
                ExpressionAttributeNames={
                    "#v": "version",
                    "#expiry": "expires_at"
                },
                ExpressionAttributeValues={
                    ":expected": expected_version,
                    ":now": int(time())
                }
            )
        except ClientError as error:
            if error.response["Error"]["Code"] == "ConditionalCheckFailedException":
                return False
            raise

        return True
