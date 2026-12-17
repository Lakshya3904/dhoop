# Data model

## Coordinates

All physical dimensions are in metres.

The courtyard origin is its southwest corner.
Positive X points east. Positive Y points north.

An obstacle is an axis-aligned rectangular footprint with
a height measured from ground level.

Seats are represented by ground-level points.

Walking distance is the length of an accessible route supplied
by the user. The demonstration values are synthetic.

The frontend must invert the vertical axis when displaying
the courtyard using SVG.

## Scheduling

All times are local to the scenario timezone.
Sessions are fixed, consecutive and non-overlapping.

Each resident receives at most one session.
A seat accommodates at most one resident per session.

Availability, wheelchair accessibility, walking distance
and sunlight eligibility are hard constraints.

Preferred start times are soft constraints.

## Data provenance

All bundled scenarios are synthetic and reproducible using
data/generate.py.

Geographic coordinates correspond to New Delhi, India.
Facility layouts and resident records are fictional.

Sunlight predictions represent geometric direct sunlight
potential under an unobstructed sky, not actual weather
or medical safety.

## Demonstration route assumptions

The standard synthetic layouts use an entrance at (12, 4).
Walking distances follow an unobstructed northward route
followed by an eastward or westward segment to each seat.

The constrained scenario preserves the original longer
walking distances to test restricted accessibility.

These distances are synthetic inputs, not measurements
from real facilities. Dhoop does not independently certify
physical accessibility or calculate real accessible routes.
