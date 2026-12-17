from math import cos, hypot, radians, sin, tan
from random import Random

from dhoop.geometry import contains_point, shadow_polygon
from dhoop.models import Obstacle
from dhoop.solar import SolarPosition

def ray_blocked(point, obstacle, sun):
    azimuth = radians(sun.azimuth)
    direction = sin(azimuth), cos(azimuth)

    near, far = 0.0, float("inf")

    bounds = [
        (obstacle.x, obstacle.x + obstacle.width),
        (obstacle.y, obstacle.y + obstacle.depth)
    ]

    for origin, velocity, (lower, upper) in zip(point, direction, bounds):
        if abs(velocity) < 1e-12:
            if not lower <= origin <= upper:
                return False
            continue

        entry = (lower - origin) / velocity
        exit = (upper - origin) / velocity

        near = max(near, min(entry, exit))
        far = min(far, max(entry, exit))

        if near > far:
            return False

    return near * tan(radians(sun.elevation)) <= obstacle.height

def test_shadow_polygons_match_independent_ray_intersections():
    rng = Random(2026)

    for i in range(1500):
        obstacle = Obstacle(
            id=f"B{i}",
            name="Reference obstacle",
            x=rng.uniform(0, 15),
            y=rng.uniform(0, 15),
            width=rng.uniform(0.5, 5),
            depth=rng.uniform(0.5, 5),
            height=rng.uniform(0.5, 15)
        )

        point = rng.uniform(0, 20), rng.uniform(0, 20)

        sun = SolarPosition(
            rng.uniform(0, 360),
            rng.uniform(1, 89)
        )

        polygon = shadow_polygon(obstacle, sun)

        assert contains_point(polygon, point) == ray_blocked(
            point, obstacle, sun
        ), f"Geometry mismatch in case {i}"

def test_bounded_shadows_preserve_courtyard_coverage():
    rng = Random(42)

    obstacle = Obstacle(
        id="B1",
        name="Reference building",
        x=2,
        y=2,
        width=4,
        depth=5,
        height=12
    )

    for _ in range(500):
        sun = SolarPosition(
            rng.uniform(0, 360),
            rng.uniform(0.001, 5)
        )

        point = rng.uniform(0, 20), rng.uniform(0, 20)

        full = shadow_polygon(obstacle, sun)
        bounded = shadow_polygon(
            obstacle, sun, max_length=hypot(20, 20)
        )

        assert contains_point(full, point) == contains_point(
            bounded, point
        )
