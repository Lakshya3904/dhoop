# Application API

GET /api/health returns service health.

GET /api/scenarios lists the bundled synthetic scenarios.

GET /api/scenarios/{id} returns the editable scenario.

POST /api/plans accepts a scenario and returns the solar
simulation, eligible sessions, optimized schedule, baseline
schedule, impact metrics and a server-generated plan ID.

POST /api/plans/{id}/repair applies a seat availability
change or revised resident arrival time.

Repair requests include an expected schedule version and
an effective session boundary.

Outdated versions return HTTP 409. The effective boundary
cannot move backwards. Historical assignments are retained.

Previous schedules are maintained on the server rather
than accepted from clients.

Plan IDs are randomly generated. Plans expire after 24 hours.

Local development uses thread-safe in-memory storage.
Local plans do not survive server restarts.

The cloud implementation will use DynamoDB conditional writes
to preserve the same version-control semantics.

The demonstration accepts synthetic scenarios only.
A synthetic flag is not a privacy or authentication control.
Do not enter real resident records into this demonstration.

The API supports up to 100 residents, 30 seats, 20 obstacles
and a four-hour planning window.

Historical appointments are treated as completed at the
selected planning boundary. Actual attendance tracking
is outside the demonstration scope.
