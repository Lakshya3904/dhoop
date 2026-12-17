from collections import Counter

from dhoop.models import Scenario
from dhoop.scheduler import Schedule


def schedule_metrics(scenario: Scenario, schedule: Schedule) -> dict:
    residents = {
        resident.id: resident
        for resident in scenario.residents
    }

    assigned = len(schedule.assignments)
    total = len(residents)

    wheelchair_total = sum(
        resident.wheelchair for resident in residents.values()
    )

    wheelchair_served = sum(
        residents[item.resident_id].wheelchair
        for item in schedule.assignments
    )

    deviations = [
        item.preference_deviation
        for item in schedule.assignments
        if item.preference_deviation is not None
    ]

    preference_total = sum(
        resident.preferred_time is not None
        for resident in residents.values()
    )

    return {
        "residents_total": total,
        "residents_assigned": assigned,
        "residents_unassigned": len(schedule.unassigned),
        "coverage_percent": round(100 * assigned / total, 2),
        "wheelchair_total": wheelchair_total,
        "wheelchair_served": wheelchair_served,
        "sunlight_minutes": sum(
            item.sunlit_minutes for item in schedule.assignments
        ),
        "preferred_total": preference_total,
        "preferred_assigned": len(deviations),
        "exact_preferred_starts": sum(
            value == 0 for value in deviations
        ),
        "preference_deviation_minutes": sum(deviations),
        "walking_distance_metres": round(sum(
            item.walking_distance for item in schedule.assignments
        ), 2),
        "unassigned_reasons": dict(Counter(
            item.reason for item in schedule.unassigned
        ))
    }
