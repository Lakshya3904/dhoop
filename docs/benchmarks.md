# Dhoop Benchmark Report

## Methodology

All experiments use the bundled synthetic scenarios.
Both allocation methods receive identical starting inputs.
The baseline is first-come-first-served allocation.
Dhoop uses minimum-cost maximum-flow optimisation.

Python version: 3.12.16

Simulation and optimisation timings are medians of 7 runs
after one warm-up. Optimisation is timed using its default
scenario-only interface.
Repair timings are single local API request measurements.
All measurements are local and exclude AWS network latency.

## Allocation results

| Scenario | Residents | FCFS served | Dhoop served | FCFS wheelchair | Dhoop wheelchair |
|---|---:|---:|---:|---:|---:|
| small | 8 | 8 | 8 | 2/2 | 2/2 |
| care_home | 24 | 22 | 24 | 4/5 | 5/5 |
| constrained | 24 | 18 | 19 | 0/5 | 0/5 |
| large | 100 | 77 | 91 | 15/20 | 20/20 |

## Sunlight and resident preferences

| Scenario | FCFS sunlight (min) | Dhoop sunlight (min) | FCFS exact starts | Dhoop exact starts | FCFS deviation (min) | Dhoop deviation (min) |
|---|---:|---:|---:|---:|---:|---:|
| small | 160 | 160 | 0 | 5 | 200 | 20 |
| care_home | 440 | 480 | 3 | 12 | 540 | 120 |
| constrained | 360 | 380 | 2 | 12 | 460 | 40 |
| large | 1540 | 1820 | 13 | 30 | 1460 | 900 |

## Local performance

| Scenario | Simulation (ms) | Optimisation call (ms) |
|---|---:|---:|
| small | 10.99 | 11.71 |
| care_home | 14.68 | 27.44 |
| constrained | 12.80 | 21.80 |
| large | 24.04 | 178.86 |

## Adaptive rescheduling

Each initially occupied seat is closed independently at 09:00.
Fresh optimisation and adaptive repair receive the same revised scenario.
An appointment is preserved only when its resident, seat, start and end remain identical.

| Closed seat | Fresh served | Repair served | Fresh preserved | Repair preserved | Repair API (ms) |
|---|---:|---:|---:|---:|---:|
| S03 | 24 | 24 | 2 | 17 | 31.75 |
| S04 | 24 | 24 | 6 | 21 | 32.46 |
| S07 | 24 | 24 | 4 | 17 | 39.56 |
| S08 | 24 | 24 | 4 | 19 | 34.24 |
| S10 | 24 | 24 | 3 | 22 | 30.35 |

## Limitations

These are synthetic engineering benchmarks, not clinical trials.
Sunlight estimates describe geometric direct-sunlight potential.
Cloud cover, medical requirements and real-world care outcomes are not modelled.
Preference deviation is summed over assigned residents with preferences;
the assigned populations can differ between allocation methods.
Runtime depends on the machine and software environment.
