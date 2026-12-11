# ThermoAI

[Run the cooling dashboard online](https://dimitrispasias57-eng.github.io/EngineeringPortfolio/thermo/) · [Recorded walkthrough](https://dimitrispasias57-eng.github.io/EngineeringPortfolio/assets/thermoai.mp4) · [Engineering portfolio](https://dimitrispasias57-eng.github.io/EngineeringPortfolio/)

The public dashboard runs the same simulation and forecast functions in a browser worker. Change a scenario or operating condition, replay the temperatures and download the simulated results. The packaged v1.0.2 release remains available below.

[![CI status on main](https://github.com/dimitrispasias57-eng/ThermoAI/actions/workflows/verify.yml/badge.svg?branch=main)](https://github.com/dimitrispasias57-eng/ThermoAI/actions/workflows/verify.yml?query=branch%3Amain) · [Release v1.0.2](https://github.com/dimitrispasias57-eng/ThermoAI/releases/tag/v1.0.2)

**Physics-Guided AI Digital Twin for Intelligent Data Centre Cooling and Energy Optimisation**

How much cooling can an operator defer before the room exceeds its temperature limit? ThermoAI lets an engineer replay the same workload, weather and equipment fault under three controllers, then inspect electricity use alongside temperature violations. It runs locally on a CPU with trained models, an interactive dashboard and a reproducible synthetic benchmark.

![ThermoAI showing a six-hour replay cursor, room temperature forecast, uncertainty and plant telemetry](docs/images/overview.png)

## Run the laboratory

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then run these commands from the repository root. The first install downloads Python and open-source packages as needed.

```sh
uv sync --frozen --python 3.12
uv run --frozen uvicorn thermoai.api:app --host 127.0.0.1 --port 8000
```

Open [the dashboard](http://127.0.0.1:8000). Press **Replay** to advance the simulated clock. Select **Cooling degradation** and **Run simulation** to compare the same 12-hour episode under rule-based, physics predictive and hybrid predictive control. Change the forecast model to see how its trajectory and uncertainty band change. Full-episode controller totals and held-out model results have separate tables.

For a first run, open **User guide** in the dashboard and follow a healthy day and a cooling failure side by side. The [dashboard user guide](src/thermoai/assets/user-guide.md) explains the controls, chart, units and alarms, and shows how to check the temperature and electricity calculations.

For Docker, run `docker compose up --build --wait` and use the same local address. [Deployment guide](docs/deployment.md)

## What the experiments found

Across **14 held-out synthetic episodes**, 30-minute room temperature MAE was **0.066 °C** for the hybrid and **0.431 °C** for nominal physics. A data-only ridge model with the same engineered features reached **0.065 °C**. The residual formulation improved the nominal model substantially. Feature design explains most of that advantage in this plant.

| Forecast model | Room MAE at 30 min | Room MAE under hot, high-load shift |
|---|---:|---:|
| Persistence | 0.816 °C | 0.799 °C |
| Nominal physics | 0.431 °C | 1.673 °C |
| Ridge | 0.107 °C | 0.779 °C |
| Neural network | 0.073 °C | 0.139 °C |
| Physics-guided residual | 0.066 °C | 0.066 °C |
| Feature-matched ridge ablation | 0.065 °C | 0.067 °C |

| Healthy operation · mean per 12 h | Cooling electricity | Time outside thermal limits |
|---|---:|---:|
| Rule-based, 22 °C | 319.22 kWh | 0 min |
| Rule-based, 25 °C ablation | 305.59 kWh | 0 min |
| Physics predictive | 303.02 kWh | 4.29 min |
| Hybrid predictive | 305.53 kWh | 0 min |

Raising the rule controller's temperature target accounts for almost the entire difference between the 22 °C rule and hybrid control. Their final stored thermal energy also differs. Under a 90% cooling-capacity loss, **all three primary strategies violated limits**. The learned alarm detected all 14 failure events within the first five-minute sample on the commissioning-policy replay. [Technical report](docs/technical-report.md) · [Full benchmark, including per-episode controller results](src/thermoai/artifacts/benchmark.json)

### Does the result survive matching the final temperatures?

On the same 14 healthy episodes, all four policies handed off to one recovery controller for six hours. Counting its electricity brought the hybrid and 25 °C rule to **470.605 and 470.614 kWh** respectively. Both stayed within the sampled thermal limits. The paired 95% bootstrap interval for hybrid minus rule was **−0.314 to +0.312 kWh**. Either strategy could use less electricity on an individual scenario. [Protocol and results](docs/matched-endpoint.md)

## System architecture

```mermaid
flowchart LR
    S[Seeded workload and weather] --> P[Two-node thermal plant]
    C[Cooling controller] -->|bounded command| P
    P --> M[Noisy sensors and metering]
    M --> F[Physics and learned forecasts]
    M --> A[Innovation detector]
    F --> C
    A -->|fallback| C
    M --> E[Energy and reliability metrics]
    F --> API[FastAPI]
    E --> API
    A --> API
    API --> UI[Local browser dashboard]
    T[Offline training and calibration] --> W[Versioned numeric weights]
    W --> F
    W --> A
```

Python, NumPy and an explicit midpoint integrator implement the thermal plant. Scikit-learn fits the small models offline. NumPy executes their exported numeric weights. FastAPI serves validated experiment requests, OpenAPI and local HTML, CSS and JavaScript. The dashboard renders SVG charts directly and requires no frontend build step.

## Reproduce the evidence

```sh
uv run python experiments/run.py --export experiments/output/episode.csv --seed 240 --scenario degradation
uv run python experiments/run.py --output experiments/output/regenerated
uv run python experiments/verify_release.py experiments/output/regenerated
uv run python experiments/dashboard_forecast.py
uv run python experiments/matched_endpoint.py
uv run pytest --cov=thermoai --cov-fail-under=85
uv run ruff check .
uv run ruff format --check .
```

The second command trains from scratch, calibrates intervals, evaluates multi-step forecasts and compares controllers on paired disturbances. The third compares every weight and scientific metric with the packaged release on the reference runtime. Machine timings are excluded. Dataset splits, units and conventions are in the [data card](datasets/README.md). Browser and packaging checks are in the [deployment guide](docs/deployment.md).

The dashboard forecast check measures the plan a reviewer sees during replay: the current command held constant for up to 30 minutes. In 112 healthy test windows the default model had 0.048 °C room MAE. Under 90% capacity loss the healthy interval covered 0 of 112 paired windows. An active detector alarm flags that limitation on the chart. The final replay sample includes the complete energy meter reading. [Forecast and cooling-load evidence](docs/technical-report.md#forecasts-as-displayed-in-the-dashboard)

## API examples

With the server running, `uv run python examples/forecast.py` prints six temperature estimates, their intervals and the estimated thermal power required to hold the predicted room temperature. For PowerShell, this request compares controllers for one equipment failure.

```powershell
$scenario = @{ seed = 240; scenario = "failure"; steps = 144 } | ConvertTo-Json
Invoke-RestMethod http://127.0.0.1:8000/api/optimisation -Method Post -ContentType application/json -Body $scenario
```

| Endpoint | Output |
|---|---|
| `POST /api/simulation` | Seeded telemetry, held sensor flags, fallback decisions, alerts and episode totals |
| `POST /api/forecast` | Conditional forecasts given scheduled load, ambient temperature and cooling commands |
| `POST /api/optimisation` | Energy and thermal metrics for all three controllers under the same scenario |
| `POST /api/anomalies` | Statistical and learned alarm flags with timestamped explanations |
| `GET /api/evaluation` | Versioned test, stress, ablation and sensitivity results |
| `GET /health` | Readiness and loaded model artifact version |

[Interactive API reference](http://127.0.0.1:8000/docs) · [OpenAPI JSON](http://127.0.0.1:8000/openapi.json)

## Scope and next experiments

The room and server are lumped thermal masses. Real racks have bypass flow, spatial hot spots, humidity constraints and equipment-specific limits. Workload and weather are treated as scheduled over the forecast horizon. The PUE proxy counts modelled IT and cooling electricity across a short episode. Field validation would require metered plant data, identified parameters, uncertain disturbance forecasts and an independent supervisory controller. A higher-fidelity EnergyPlus benchmark would test whether the matched-endpoint result transfers to a different plant.

## Project materials

- [One-page engineering case study](output/pdf/ThermoAI-case-study.pdf)
- [Technical report and governing equations](docs/technical-report.md)
- [Learning and interview guide](docs/interview-guide.md)
- [Demonstration script, CV bullets, LinkedIn draft and skills mapping](docs/portfolio.md)
- [Release audit](docs/audit.md) · [Development log](DEVELOPMENT_LOG.md) · [Roadmap](ROADMAP.md)

![Cooling failure replay showing paired strategy results, model comparison and alarm history](docs/images/fault-analysis.png)

Original project code, documentation and synthetic outputs are provided under the [MIT licence](LICENSE). Dependencies retain their respective licences.
