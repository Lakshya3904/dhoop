import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent

NAMES = [
    "Meera", "Ramesh", "Anita", "Suresh",
    "Kamala", "Mohan", "Leela", "Prakash",
    "Savita", "Arun", "Usha", "Vijay",
    "Nirmala", "Ashok", "Lata", "Rajesh",
    "Shanti", "Ravi", "Geeta", "Deepak",
    "Sudha", "Naresh", "Uma", "Mahesh"
]

POSITIONS = [
    (5, 6), (9, 10), (13, 14), (17, 17), (21, 6),
    (5, 10), (9, 14), (13, 17), (17, 6), (21, 10),
    (5, 14), (9, 17), (13, 6), (17, 10), (21, 14),
    (5, 17), (9, 6), (13, 10), (17, 14), (21, 17),
    (5, 8), (9, 8), (13, 8), (17, 8), (21, 8)
]


def make_seats(count, constrained=False):
    return [
        {
            "id": f"S{i + 1:02d}",
            "x": x,
            "y": y,
            "accessible": i % 3 == 0,
            "walking_distance": x + y - 4 if constrained else abs(x - 12) + y - 4,
            "available": True
        }
        for i, (x, y) in enumerate(POSITIONS[:count])
    ]


def make_residents(count):
    residents = []

    for i in range(count):
        wheelchair = i % 5 == 0

        if i % 4 == 0:
            start, end, preferred = "09:00", "10:00", "09:20"
        elif i % 4 == 1:
            start, end, preferred = "09:40", "11:00", "10:20"
        elif i % 4 == 2:
            start, end, preferred = "10:00", "12:00", "11:00"
        else:
            start, end, preferred = "09:00", "12:00", None

        name = NAMES[i % len(NAMES)]

        if i >= len(NAMES):
            name = f"{name} {i // len(NAMES) + 1}"

        residents.append({
            "id": f"R{i + 1:03d}",
            "name": name,
            "wheelchair": wheelchair,
            "max_walking_distance": 18 if wheelchair else (25 if i % 3 == 0 else None),
            "available_from": start,
            "available_until": end,
            "preferred_time": preferred
        })

    return residents


def make_scenario(scenario_id, name, resident_count, seat_count, constrained=False):
    return {
        "id": scenario_id,
        "name": name,
        "synthetic": True,
        "location": {
            "name": "New Delhi, India",
            "latitude": 28.6139,
            "longitude": 77.2090,
            "timezone": "Asia/Kolkata"
        },
        "date": "2026-12-20",
        "start_time": "09:00",
        "end_time": "12:00",
        "session_minutes": 20,
        "courtyard": {
            "width": 24,
            "depth": 18,
            "obstacles": [
                {
                    "id": "B01",
                    "name": "Main residence",
                    "x": 0,
                    "y": 0,
                    "width": 24,
                    "depth": 4,
                    "height": 6
                },
                {
                    "id": "B02",
                    "name": "West wing",
                    "x": 0,
                    "y": 4,
                    "width": 3,
                    "depth": 14,
                    "height": 4
                }
            ],
            "seats": make_seats(seat_count, constrained)
        },
        "residents": make_residents(resident_count)
    }


def main():
    scenarios = [
        ("constrained", "Restricted access stress scenario", 24, 10),
        ("small", "Small courtyard", 8, 4),
        ("care_home", "Winter care home", 24, 10),
        ("large", "Large retirement facility", 100, 25)
    ]

    for scenario_id, name, residents, seats in scenarios:
        scenario = make_scenario(scenario_id, name, residents, seats, scenario_id == 'constrained')
        path = ROOT / f"{scenario_id}.json"
        path.write_text(json.dumps(scenario, indent=2) + "\n")
        print(f"{path.name}: {residents} residents, {seats} seats")


if __name__ == "__main__":
    main()
