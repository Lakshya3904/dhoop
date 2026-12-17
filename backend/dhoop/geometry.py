from math import cos, hypot, radians, sin, tan

from dhoop.models import Obstacle
from dhoop.solar import SolarPosition

Point = tuple[float, float]
Polygon = list[Point]

EPSILON = 1e-9

def cross(origin: Point, a: Point, b: Point) -> float:
    return (
        (a[0] - origin[0]) * (b[1] - origin[1])
        - (a[1] - origin[1]) * (b[0] - origin[0])
    )

def convex_hull(points: list[Point]) -> Polygon:
    points = sorted(set(points))

    if len(points) <= 1:
        return points

    lower = []

    for point in points:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], point) <= 0:
            lower.pop()

        lower.append(point)

    upper = []

    for point in reversed(points):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], point) <= 0:
            upper.pop()

        upper.append(point)

    return lower[:-1] + upper[:-1]

def footprint(obstacle: Obstacle) -> Polygon:
    x, y = obstacle.x, obstacle.y
    right = x + obstacle.width
    top = y + obstacle.depth

    return [(x, y), (right, y), (right, top), (x, top)]

def shadow_vector(
    height: float,
    sun: SolarPosition,
    max_length: float | None = None
) -> Point:
    if not sun.daylight:
        raise ValueError("Shadow projection requires daylight")

    length = height / tan(radians(sun.elevation))

    if max_length is not None:
        length = min(length, max_length)

    direction = radians(sun.azimuth)

    return -length * sin(direction), -length * cos(direction)

def shadow_polygon(
    obstacle: Obstacle,
    sun: SolarPosition,
    max_length: float | None = None
) -> Polygon:
    if not sun.daylight:
        return []

    base = footprint(obstacle)
    dx, dy = shadow_vector(obstacle.height, sun, max_length)

    projected = [(x + dx, y + dy) for x, y in base]

    return convex_hull(base + projected)

def contains_point(polygon: Polygon, point: Point) -> bool:
    if len(polygon) < 3:
        return False

    for i, start in enumerate(polygon):
        end = polygon[(i + 1) % len(polygon)]
        edge_length = hypot(end[0] - start[0], end[1] - start[1])

        if cross(start, end, point) < -EPSILON * edge_length:
            return False

    return True

def is_sunlit(
    point: Point,
    sun: SolarPosition,
    shadows: list[Polygon]
) -> bool:
    return sun.daylight and not any(
        contains_point(polygon, point) for polygon in shadows
    )
