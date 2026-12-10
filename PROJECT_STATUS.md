# Project status

**Release 1.0.2** adds the in-app user guide, clearer cooling metrics, fault warnings beside the forecast and full-episode temperature-limit comparisons.

All 56 healthy controller replays met the endpoint checks. After recovery, the hybrid used 0.009 kWh less than the 25 °C rule on average, with a paired interval spanning zero. [Matched-endpoint report](docs/matched-endpoint.md)

| Phase | Verified deliverable |
|---|---|
| 0 · Feasibility | Separate Git repository, industry requirements, alternative review and acceptance gates |
| 1 · Physics and data | Two-state plant, independent numerical reference, energy balance, seeded sensor and fault generation |
| 2 · Forecasts | Five models plus a feature-matched ablation, chronological holdout, marginal intervals, shifted inputs and structural sensitivity |
| 3 · Control | Three primary controllers, 168 held-out controller runs, matched-target ablation and stored-heat accounting |
| 4 · Diagnostics | Statistical and learned detectors evaluated per condition, with false alarms, event counts and conditional delays |
| 5 · Interface | Full-episode replay and alarm guidance verified in Edge and Chromium, including the final meter reading, shortened forecast and restart |
| 6 · Engineering | 33 tests passed on Windows and Linux with 99.09% backend and computational statement coverage. The installed wheel and non-root container passed the HTTP audit |
| 7 · Presentation | README, technical report, system diagram, PDF case study, two screenshots, demonstration script and career/interview materials |
| 8 · Assessment | Repeated benchmark, standalone HTTP audit on two deployments, documented five-perspective review |

GitHub Actions passed on `main` at commit `b7089c3` after the workflow moved to Node.js 24 actions. All 33 tests passed with 99.09% backend and computational statement coverage. [Verified CI run](https://github.com/dimitrispasias57-eng/ThermoAI/actions/runs/48536896956)

The flagship result is the ablation comparison. The simulator supports a large correction to nominal physics and a very small healthy energy difference between the hybrid and a conventional rule with a comparable setpoint. Field validation is a separate research milestone. [Release audit](docs/audit.md)

