# Release audit · ThermoAI 1.0

## Independent checks

The numerical reference uses a separately assembled ODE and SciPy's adaptive solver. The deployment audit is a standalone standard-library client with no imports from the twin. It derives thermal and electrical energy from returned interval powers, recomputes PUE, checks paired IT and weather trajectories, and tests capacity and ramp limits. It exercises six scenarios and three controllers at maximum supported workload and ambient offsets on a separate seed. Both native and container deployments passed all 18 replays. These are independent computational checks performed within the project. External scientific peer review and site validation remain open.

| Check | Evidence observed |
|---|---|
| Unit, numerical and API tests | 33 tests passed on Windows CPython 3.12.14 and Linux CPython 3.12.16 |
| Computational and backend coverage | 434 of 438 executable statements, 99.09%, including API and response schemas |
| Regeneration | A second complete training/evaluation run reproduced all saved weights and scientific metrics on the reference environment |
| Lint and formatting | Ruff check and Ruff format check passed |
| Dependency advisories | pip-audit reported no known vulnerabilities in the locked runtime closure at verification time |
| Browser | Windows Edge and Linux Chromium passed replay, model switching, active-alarm messaging, final energy reconciliation, restart and layout at 390 px |
| Distribution | Built wheel includes numeric artifacts, dashboard assets and MIT licence. Compose built with pinned base digests, ran as UID 10001 with a read-only root filesystem and passed health and HTTP checks |
| Publication materials | Dashboard screenshots came from the live service. One-page case study rendered and text-extracted. README metrics cross-checked against the saved benchmark |

GitHub Actions verified commit `b7089c3` on a hosted Ubuntu runner. Ruff, all 33 tests, the dependency audit, Chromium replay, Docker Compose health checks and all 18 API stress replays passed. The run recorded 99.09% backend and computational statement coverage and zero check annotations. [Verified CI run](https://github.com/dimitrispasias57-eng/ThermoAI/actions/runs/48536896956)

Reproduce the external checks with `uv run python experiments/audit_api.py http://127.0.0.1:8000`. Reproduction, browser and container commands are in the [deployment guide](deployment.md).

The final rehearsal used a clean Git clone. A new locked environment regenerated the release weights and benchmark. A separate runtime-only environment installed the built wheel and served its dashboard, forecast example and 18 stressed HTTP replays. A fresh Compose build passed the same audit. A conditional forecast check branched the plant from each dashboard origin under the displayed command. The nominal healthy interval contained 109 of 112 healthy room temperatures and zero of 112 temperatures under severe capacity loss. [Forecast results](../benchmarks/dashboard_forecast.json)

## Five review perspectives

| Perspective | Finding | Resolution or remaining boundary |
|---|---|---|
| Senior AI engineer | A residual model could receive credit for the value of its engineered features | Added a feature-matched direct ridge ablation. Its healthy error was marginally lower and its inference faster |
| Scientific ML researcher | A synthetic twin can validate against an overly similar plant | Perturbed capacitances, envelope and conductance separately. The large conductance-shift error argues for measured identification. External plant validation remains open |
| Industrial engineering manager | A gross energy reduction can come from a warmer room or an unavailable chiller | Reported a matched-target conventional rule, terminal thermal inventory and violation minutes. Capacity failure still defeats every controller |
| Software architect | A range guard can miss a malfunction occurring inside familiar operating conditions | Added innovation-triggered fallback, guarded candidate trajectories, bounded requests, numeric weights, package tests and independent endpoint checks |
| Technical recruiter | An attractive screenshot gives little evidence of the underlying contribution | Linked executable reproduction commands, actual benchmark data, a short case study, a demo script and claim-specific CV bullets |

## Remaining limits

The release supports research demonstrations on one machine. Real deployment requires independently forecast disturbances, equipment-specific limits, identified plant parameters, supervisory interlocks, service monitoring and external validation. Short-run PUE proxy and healthy synthetic forecast fidelity cannot establish operational savings. Timing measurements exclude service overhead unless explicitly labelled as replay time.
