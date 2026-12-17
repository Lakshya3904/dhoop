from dataclasses import dataclass
from threading import Lock
from time import time
from typing import Protocol

from dhoop.models import Scenario
from dhoop.scheduler import Schedule


@dataclass(frozen=True)
class Plan:
    scenario: Scenario
    schedule: Schedule
    version: int
    effective_minute: int
    expires_at: int


class PlanStore(Protocol):
    def create(self, plan_id: str, plan: Plan) -> None: ...

    def get(self, plan_id: str) -> Plan | None: ...

    def replace(
        self, plan_id: str, expected_version: int, plan: Plan
    ) -> bool: ...


class MemoryPlanStore:
    def __init__(self, capacity=100):
        self.plans: dict[str, Plan] = {}
        self.lock = Lock()
        self.capacity = capacity

    def create(self, plan_id: str, plan: Plan) -> None:
        with self.lock:
            now = time()

            self.plans = {
                key: value
                for key, value in self.plans.items()
                if value.expires_at > now
            }

            if len(self.plans) >= self.capacity:
                raise OverflowError("Local plan storage is full")

            if plan_id in self.plans:
                raise ValueError("Plan ID already exists")

            self.plans[plan_id] = plan

    def get(self, plan_id: str) -> Plan | None:
        with self.lock:
            plan = self.plans.get(plan_id)

            if plan is None:
                return None

            if plan.expires_at <= time():
                del self.plans[plan_id]
                return None

            return plan

    def replace(
        self, plan_id: str, expected_version: int, plan: Plan
    ) -> bool:
        with self.lock:
            current = self.plans.get(plan_id)

            if current is None or current.expires_at <= time():
                return False

            if current.version != expected_version:
                return False

            self.plans[plan_id] = plan

            return True
