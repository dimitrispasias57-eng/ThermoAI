# Development log

## Scope and feasibility

Created an isolated repository. Selected a CPU path and deterministic scenario replays. Established chronological episode splits, energy accounting and independent numerical verification as release gates.

## Plant and experiment checkpoint

Nine physical and scenario tests passed, including a separately assembled SciPy reference integration. Trained five forecasting methods and a feature-matched ablation. Added conditional forecast intervals, paired constrained-control trials, a matched-setpoint ablation, innovation alarms and one-at-a-time parameter sensitivity.

## Interface and design review

The first desktop and mobile browser smoke run passed. The initial benchmark used development seeds 54–67. The dashboard exposed a mismatch between commissioning temperatures and the predictive controller's regular operating temperature. Widened commissioning setpoints to 21–26 °C and restricted admissible hybrid candidates to the observed training feature ranges. Reserved later seeds 120–133 for final reporting. Added a positive room-holding load estimate to each forecast. Final evaluation uses the same fixed model choices for all release scenarios.

## Fault review and release freeze

The provisional 120–133 cohort exposed sustained degradation that could remain inside the input ranges. Added online innovation monitoring and a six-step fallback hold. Reclassified those seeds as development data. Froze the engineering decisions before scoring 14 later episodes at indices 240, 244, ..., 292. This last cohort spans multiple synthetic seasons. Repeated the complete experiment into a new directory and compared weights and scientific metrics within numerical tolerance.

## Packaging and portfolio

Validated the dashboard in Edge and captured both screenshots. Executed tests on Windows and in a fresh Linux environment. Built and ran the pinned Compose image under a dedicated local WSL verification distribution. Checked the non-root identity, health endpoint and forecast client. The release image carries application assets and models. The standalone example script runs from the source checkout or can be piped into the container. Documented matched-setpoint results, terminal heat inventory, event misses and structural sensitivity.

## Matched thermal endpoints

Extended all four healthy operating policies with the same six-hour recovery at 100 kW IT and 24 °C ambient. All 56 replays met the two-node, stored-energy and actuator endpoint checks. Resampled complete paired episodes to quantify variation. Added equilibrium metering, actuator continuity, offsetting node errors and full-result regeneration tests. The 32-test Windows suite passed with 99.09% backend and computational statement coverage. [Results and protocol](docs/matched-endpoint.md)

## Final release rehearsal

Corrected the dashboard cursor to reach the final sensor reading. The forecast shortens to the remaining schedule, and the final cooling electricity now reconciles with the strategy table. An active innovation alarm labels the healthy-equipment assumption on the chart. Evaluated the displayed fixed-command forecast through the API on 224 counterfactual plant branches and documented temperature error, interval coverage and cooling-load bias.

Installed from a clean clone, regenerated all reference experiments, and ran all 33 tests on Windows and Linux. Verified a wheel installation using only locked runtime dependencies, rebuilt the non-root Compose service, and exercised full replay in Edge and Chromium. The desktop preview runs on loopback. GitHub hosting and field trials are outside this local release.

## Patch release 1.0.1

Pinned checkout and setup-uv to Node.js 24 releases. Added the main-branch CI badge and release link to the README and linked the verified hosted run from the project status and audit. Updated the package, lockfile, dashboard and OpenAPI version for the wheel rebuild.

