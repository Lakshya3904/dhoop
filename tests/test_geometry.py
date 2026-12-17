from math import sqrt

import pytest

from dhoop.geometry import convex_hull, contains_point, is_sunlit, shadow_polygon, shadow_vector
from dhoop.models import Obstacle
from dhoop.solar import SolarPosition

@pytest.fixture
def building():
    return Obstacle(
        id="B1",
        name="Test building",
        x=4,
        y=4,
        width=2,
        depth=2,
        height=2
    )

def test_convex_hull_removes_interior_points():
    points = [(0, 0), (2, 0), (2, 2), (0, 2), (1, 1), (0, 0)]

    assert convex_hull(points) == [
        (0, 0), (2, 0), (2, 2), (0, 2)
    ]

@pytest.mark.parametrize("azimuth,expected", [
    (0, (0, -2)),
    (90, (-2, 0)),
    (180, (0, 2)),
    (270, (2, 0))
])
def test_cardinal_shadow_directions(azimuth, expected):
    sun = SolarPosition(azimuth, 45)

    assert shadow_vector(2, sun) == pytest.approx(expected)

def test_lower_sun_creates_longer_shadow():
    low = shadow_vector(4, SolarPosition(180, 15))
    high = shadow_vector(4, SolarPosition(180, 60))

    assert low[1] > high[1]

def test_shadow_length_proportional_to_height():
    sun = SolarPosition(180, 45)

    assert shadow_vector(6, sun)[1] == pytest.approx(6)
    assert shadow_vector(12, sun)[1] == pytest.approx(12)

def test_south_sun_casts_north_shadow(building):
    polygon = shadow_polygon(building, SolarPosition(180, 45))

    assert contains_point(polygon, (5, 7))
    assert not contains_point(polygon, (5, 9))
    assert not contains_point(polygon, (5, 3))

def test_east_sun_casts_west_shadow(building):
    polygon = shadow_polygon(building, SolarPosition(90, 45))

    assert contains_point(polygon, (3, 5))
    assert not contains_point(polygon, (7, 5))

def test_diagonal_shadow_is_not_bounding_rectangle(building):
    building.height = sqrt(2)

    polygon = shadow_polygon(building, SolarPosition(45, 45))

    assert len(polygon) == 6
    assert contains_point(polygon, (3.5, 4))
    assert not contains_point(polygon, (3.2, 5.8))

def test_boundary_is_treated_as_shaded(building):
    polygon = shadow_polygon(building, SolarPosition(180, 45))

    assert contains_point(polygon, (5, 8))

def test_sunlit_point(building):
    sun = SolarPosition(180, 45)
    shadows = [shadow_polygon(building, sun)]

    assert is_sunlit((10, 10), sun, shadows)
    assert not is_sunlit((5, 7), sun, shadows)

def test_overlapping_shadows():
    first = [(0, 0), (3, 0), (3, 3), (0, 3)]
    second = [(2, 2), (5, 2), (5, 5), (2, 5)]
    sun = SolarPosition(180, 45)

    assert not is_sunlit((2.5, 2.5), sun, [first, second])
    assert not is_sunlit((4, 4), sun, [first, second])
    assert is_sunlit((6, 6), sun, [first, second])

def test_night_has_no_direct_sunlight(building):
    sun = SolarPosition(180, -10)

    assert shadow_polygon(building, sun) == []
    assert not is_sunlit((10, 10), sun, [])

def test_horizon_is_not_daylight():
    assert not SolarPosition(90, 0).daylight

def test_near_horizon_projection_can_be_bounded():
    sun = SolarPosition(180, 0.001)

    assert shadow_vector(10, sun, max_length=30) == pytest.approx((0, 30))
