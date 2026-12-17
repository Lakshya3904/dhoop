# Scheduling optimisation

Dhoop models scheduling as a capacitated bipartite graph.

The source connects to resident nodes. Resident nodes connect
to feasible seat-session nodes. Each seat-session node connects
to the sink.

Every edge has a capacity of one.

An assignment edge exists only when the session satisfies
sunlight eligibility, operational availability, resident
availability, wheelchair accessibility and walking distance.

## Objective

The optimiser follows these priorities in order:

1. Maximise the number of residents accommodated.
2. Maximise the number of wheelchair users accommodated.
3. Minimise the sum of feasible-choice counts for assigned
   residents, giving preference to residents with fewer options.
4. Minimise total deviation from requested start times.
5. Minimise total walking distance.

The algorithm uses minimum-cost maximum-flow.

Integer costs are encoded using bounds derived from the
number of residents and maximum component costs. Therefore,
a lower-priority objective cannot override a higher one.

The resulting schedule is optimal for this defined objective
and fixed-session model.

## Baseline

First-come-first-served allocation follows resident input
order and selects the earliest feasible unoccupied session,
preferring shorter walking distances when times are equal.

Both methods use identical hard constraints and solar inputs.

## Verification

The optimiser is checked against exhaustive enumeration
on small generated scheduling problems.

All bundled scenarios are tested for assignment validity,
accessibility, walking distance, availability and conflicts.

## Limitations

Fairness is defined within a single planning period.
Long-term allocation fairness across multiple days is not
currently modelled.

Sunlight eligibility is based on minute-resolution geometric
sampling, not a guarantee of actual sunshine.

## Adaptive rescheduling

Changes such as seat closures or revised resident availability
can trigger a repair of an existing schedule.

The repair algorithm preserves the original hard constraints.

Its objectives are:

1. Maximise residents accommodated.
2. Maximise wheelchair users accommodated.
3. Maximise unchanged future assignments.
4. Prioritise residents with fewer feasible choices.
5. Minimise preferred-time deviation.
6. Minimise walking distance.

An unchanged assignment means the same resident, seat and
session start time.

An effective session boundary separates immutable historical
assignments from future assignments that can be repaired.

Residents whose sessions have already been completed cannot
receive another assignment.

The previous schedule must belong to the same scenario and
planning period. Historical records are not reinterpreted
using revised future availability.

Emergency relocation during an ongoing session is outside
the current scope.

The repair objective is verified against exhaustive
enumeration on generated scheduling problems.
