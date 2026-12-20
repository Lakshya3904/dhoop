# Dhoop

**Making every minute of winter sunlight count.**

Dhoop helps elderly care facilities allocate limited sunlit
outdoor seating during winter.

It combines solar geometry, spatial simulation and mathematical
optimisation to produce accessible, preference-aware schedules.

## The problem

Winter shadows change throughout the day. A seat that receives
sunlight in the morning may be shaded later.

For residents with limited mobility, finding a suitable seat
also means considering wheelchair access, walking distance,
availability and personal preferences.

## Our solution

Dhoop identifies feasible sunlit seating sessions and allocates
them to residents using minimum-cost maximum-flow optimisation.

When a seat becomes unavailable or a resident arrives late,
adaptive rescheduling preserves existing feasible appointments
instead of unnecessarily rebuilding the entire schedule.

## Features

- Interactive sunlight and shadow simulation.
- Minute-resolution solar position calculations.
- Accessibility-aware scheduling.
- Editable courtyard layouts and resident preferences.
- Adaptive seat closure and late arrival handling.
- Daily schedules with CSV export.
- Comparative impact reports.
- Persistent, versioned schedules on AWS.

## Architecture

    React and TypeScript dashboard
                 |
    Local authenticated gateway
                 |
        Signed HTTPS requests
                 |
         Amazon API Gateway
          IAM authentication
                 |
             AWS Lambda
          /             \
    Solar simulation    DynamoDB
    Schedule optimisation
    Adaptive repair

The production frontend runs locally through an authenticated
gateway. AWS Lambda performs simulation and optimisation.
DynamoDB provides persistent schedule storage and atomic
revision checks.

Infrastructure is defined using AWS SAM and CloudFormation.

## Measured impact

Both allocation methods receive identical synthetic inputs.

| Scenario | Residents | First come | Dhoop |
|---|---:|---:|---:|
| Small | 8 | 8 | 8 |
| Care home | 24 | 22 | 24 |
| Constrained | 24 | 18 | 19 |
| Large facility | 100 | 77 | 91 |

In the large facility scenario:

- 18.2% more residents accommodated.
- 60.9% fewer unassigned residents.
- Wheelchair coverage improved from 15/20 to 20/20.

Across five independent seat closure experiments, adaptive
repair preserved an average of 19.2 appointments out of 24,
compared with 3.8 for fresh optimisation.

All 24 residents remained accommodated in every experiment.

See [Benchmark report](docs/benchmarks.md) for the complete
methodology and reproducible measurements.

## Technology

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Vite, SVG |
| Backend | Python 3.12, FastAPI, Pydantic |
| Solar calculations | Astral |
| Optimisation | NetworkX |
| Cloud computation | AWS Lambda |
| API | Amazon API Gateway |
| Persistence | Amazon DynamoDB |
| Infrastructure | AWS SAM, CloudFormation |
| Testing | Pytest, Moto, Playwright |

## Run locally

Requirements: Python 3.12, uv, Node.js and npm.

Install dependencies from the repository root:

    uv sync --locked
    cd frontend
    npm ci
    cd ..

Start the backend:

    PYTHONPATH=backend uv run --locked uvicorn dhoop.api:app --host 127.0.0.1 --port 8000

In another terminal:

    cd frontend
    npm run dev -- --host 127.0.0.1

Open http://localhost:5173.

Local mode uses in-memory storage and requires no AWS account.

## Run with AWS

See the [AWS deployment guide](docs/deployment.md) for
authentication, deployment and cloud verification.

## Testing and benchmarks

Run from the repository root:

    PYTHONPATH=.:backend uv run --locked pytest -q

Reproduce the benchmark report:

    PYTHONPATH=.:backend uv run --locked python scripts/benchmark.py

The implementation has passed 106 Python tests and nine
Playwright browser tests.

Live AWS verification demonstrated authenticated schedule
generation, persistent revisions, adaptive repair and stale
update rejection.

## Security and privacy

AWS credentials remain outside the browser and repository.
API Gateway requires IAM authentication. Lambda permissions
are restricted to required database and logging resources.

Plans expire logically after 24 hours. DynamoDB TTL handles
asynchronous deletion.

All demonstration residents and courtyard layouts are synthetic.

The local AWS gateway is intended for a trusted computer,
not public multi-user hosting.

## Limitations

Dhoop estimates geometric direct-sunlight potential rather
than guaranteed weather-dependent sunlight exposure.

It does not model clinical requirements, cloud cover, complex
three-dimensional obstacles or real-world health outcomes.

Accessibility calculations depend on the supplied layout
and walking-distance information.

## Documentation

- [Data model](docs/data-model.md)
- [Optimisation design](docs/optimization.md)
- [API reference](docs/api.md)
- [Benchmark report](docs/benchmarks.md)
- [AWS deployment guide](docs/deployment.md)

Built for a winter-focused AWS hackathon.
