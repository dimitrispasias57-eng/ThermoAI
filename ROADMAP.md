# Delivery gates

| Phase | Acceptance evidence |
|---|---|
| 0 · Scope | Isolated repository, CPU environment, industry and alternative review, documented engineering choices |
| 1 · Plant | Flux balance, time refinement against independent solver, causal telemetry, seeded generation |
| 2 · Forecast | Five models on chronological episodes, multi-horizon errors, latency, calibrated intervals, stress test |
| 3 · Control | Paired disturbances, bounded commands, thermal violations and energy accounting |
| 4 · Diagnostics | Statistical and learned detectors, healthy false alarms, event detection delay and misses |
| 5 · Interface | Validated API routes, interactive dashboard, local browser smoke test |
| 6 · Engineering | Locked dependencies, lint, core coverage ≥85%, audit and container workflow |
| 7 · Presentation | Reproducible benchmark, capture real dashboard, write report and career materials |
| 8 · Review | Cross-check published results, package contents, browser operation and scientific limits |

Status and verification commands are recorded in PROJECT_STATUS.md.

The follow-up on matched terminal heat is complete. It meters a common recovery period and reports paired uncertainty across the healthy release cohort. [Evidence](docs/matched-endpoint.md)

All local release gates passed. The final acceptance record includes independent package and browser runs and an evaluation of the forecast shown during replay. [Release audit](docs/audit.md)

