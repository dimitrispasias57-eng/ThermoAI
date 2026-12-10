# Project status

**Release 1.0 · local research demonstrator verified**

**Follow-up experiment.** All 56 healthy controller replays met the endpoint checks. After recovery, the hybrid used 0.009 kWh less than the 25 °C rule on average, with a paired interval spanning zero. The expanded suite passed 32 tests on Windows. The release verification below records the original 28-test cross-platform run. [Matched-endpoint report](docs/matched-endpoint.md)

| Phase | Verified deliverable |
|---|---|
| 0 · Feasibility | Separate Git repository, industry requirements, alternative review and acceptance gates |
| 1 · Physics and data | Two-state plant, independent numerical reference, energy balance, seeded sensor and fault generation |
| 2 · Forecasts | Five models plus a feature-matched ablation, chronological holdout, marginal intervals, shifted inputs and structural sensitivity |
| 3 · Control | Three primary controllers, 168 held-out controller runs, matched-target ablation and stored-heat accounting |
| 4 · Diagnostics | Statistical and learned detectors evaluated per condition, with false alarms, event counts and conditional delays |
| 5 · Interface | Local browser dashboard, validated HTTP contracts, desktop and mobile smoke |
| 6 · Engineering | 28 tests on Windows and Linux, 99.09% statement coverage, runtime dependency audit, built wheel and running non-root container |
| 7 · Presentation | README, technical report, system diagram, PDF case study, two screenshots, demonstration script and career/interview materials |
| 8 · Assessment | Repeated benchmark, standalone HTTP audit on two deployments, documented five-perspective review |

The GitHub workflow has been verified through its component checks locally. A hosted run requires a repository on GitHub. All publication and external communication remain under the project owner's control.

The flagship result is the ablation comparison. The simulator supports a large correction to nominal physics and a very small healthy energy difference between the hybrid and a conventional rule with a comparable setpoint. Field validation is a separate research milestone. [Release audit](docs/audit.md)

