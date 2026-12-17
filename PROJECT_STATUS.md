# Dhoop Project Status

## Objective

Build an original winter-focused AWS application that helps
elderly care facilities allocate limited sunlit seating fairly
and accessibly.

## Hackathon requirements

- Winter or festive season relevance.
- Meaningful use of AWS services or AWS open-source tools.
- Working and usable product.
- Three-minute recorded demonstration.
- AWS Builder Center student verification.

## Judging criteria

1. Idea and impact.
2. Built on AWS.
3. Design and usability.
4. Execution.
5. Demo video.

## Core features

- Editable courtyard layout.
- Solar position calculation.
- Dynamic shadow simulation.
- Accessible seating allocation.
- Preference-aware scheduling.
- Adaptive rescheduling.
- Measurable comparison against first-come-first-served allocation.

## Technical decisions

- Python 3.12 backend.
- Astral for solar position calculations.
- NetworkX for minimum-cost maximum-flow optimisation.
- Pydantic for data validation.
- React, TypeScript and SVG frontend.
- AWS Lambda, API Gateway, DynamoDB and Amplify.
- AWS SAM for infrastructure deployment.
- Fixed, non-overlapping scheduling sessions.
- One session per resident in the initial implementation.
- Synthetic demonstration datasets, clearly labelled.
- No paid third-party API or external dataset dependency.
- Geometric sunlight availability, not a medical recommendation
  or a guarantee of actual sunshine.

## Development checklist

- [x] Understand hackathon requirements.
- [x] Select project idea.
- [x] Assess technical and dataset feasibility.
- [x] Verify development environment.
- [x] Install AWS CLI and SAM CLI.
- [x] Verify repository and dependencies.
- [x] Define data models and demonstration datasets.
- [x] Implement solar engine.
- [x] Implement shadow geometry engine.
- [x] Implement scheduling engine.
- [x] Implement adaptive rescheduling.
- [ ] Complete algorithm testing and benchmarks.
- [x] Implement backend API.
- [x] Build interactive frontend.
- [ ] Configure AWS authentication.
- [ ] Deploy and verify AWS infrastructure.
- [ ] Complete UI polish and end-to-end testing.
- [ ] Prepare documentation and architecture diagram.
- [ ] Complete student verification.
- [ ] Record three-minute demonstration.
- [ ] Complete final requirements audit.
- [ ] Submit project.

## Known blockers

AWS authentication is not configured.
Exact submission deadline is not independently confirmed.

## Development rules

Verify actual outputs before marking any task complete.
Keep the core implementation focused and reliable.
Do not introduce unnecessary dependencies or features.
Never commit credentials.
Never fabricate benchmark results.

## Verified engineering milestones

- 47 automated tests passed.
- 1500 independent ray-intersection comparisons passed.
- 500 bounded-shadow comparison cases passed.
- Minute-resolution sunlight simulation implemented and tested.
- Four synthetic scenarios generated and validated.
- Care home simulation completed in 0.0212 seconds.
- Large facility simulation completed in 0.0419 seconds.
- Standard synthetic route distances corrected.
- Original restricted layout retained as a stress scenario.
- Git author identity configured.

## Scheduling verification

- 58 automated tests passed.
- 40 generated scheduling problems verified against exhaustive search.
- All four synthetic scenarios satisfy the scheduling constraints.
- Care home allocation improved from 22/24 to 24/24 residents.
- Large facility allocation improved from 77/100 to 91/100 residents.
- Large facility wheelchair allocation improved from 15/20 to 20/20.
- Large facility optimisation runtime measured at 0.1477 seconds.
- Restricted scenario correctly rejects five unreachable wheelchair users.

## Adaptive rescheduling verification

- 67 automated tests passed.
- 30 additional exhaustive optimisation comparisons passed.
- All five occupied-seat closure scenarios tested.
- All 24 residents remained accommodated in each closure scenario.
- Adaptive repair preserved more assignments than fresh optimisation
  in every tested closure scenario.

## Backend API verification

- 86 automated tests passed.
- Care home API runtime measured at 0.0491 seconds.
- All 24 residents accommodated.
- Seat S04 closure preserved 21 of 24 assignments.
- Stale updates correctly rejected with HTTP 409.
- Server-controlled schedule history implemented.

## Frontend design

- Charcoal workspace with warm golden sunlight accents.
- Bold typography and restrained architectural styling.
- Map-centric interface with custom SVG geometry.
- Responsive layout and accessible controls.
- All metrics originate from the backend.
- Visual changes must not alter technical functionality.

## Frontend verification

- React and TypeScript production build passed.
- All five application views visually inspected.
- Nine Playwright browser tests passed.
- Interactive solar timeline and geometry verified.
- Seat closure, reopening and adaptive repair verified.
- Resident preference and courtyard editing verified.
- Late arrival handling verified.
- CSV export and schedule search verified.
- Invalid input recovery verified.
- Mobile viewport overflow resolved.
- Final frontend visual direction approved for deployment.
