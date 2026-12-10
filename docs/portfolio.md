# ThermoAI portfolio materials

## Demonstration script · about 90 seconds

| Time | Show | Narration |
|---|---|---|
| 0–12 s | Open the overview on normal operation, seed 57 | “What would justify changing a data centre cooling setpoint? This dashboard runs a synthetic room and server model so I can compare decisions under repeatable conditions.” |
| 12–27 s | Press Replay and switch the forecast between Physics only and Hybrid | “Each five-minute measurement starts a new conditional forecast. This band comes from error on separate calibration episodes. The command is held constant while scheduled load and weather change.” |
| 27–45 s | Select Cooling degradation and Run simulation | “All three controllers now see the same disturbance. The hybrid watches whether its predictions agree with measurements and can fall back to a conservative rule after an alarm.” |
| 45–60 s | Scroll to Strategy comparison and Alarm history | “I compare electricity with thermal violations and fallback decisions. If capacity collapses, a lower electricity reading can simply mean less heat was removed.” |
| 60–76 s | Show forecast performance and the README ablation | “The hybrid reached 0.066 degrees mean room error at thirty minutes. Direct regression with matched physical features reached 0.065. The feature choice mattered more here than adding a residual architecture.” |
| 76–90 s | Show the matched-endpoint comparison in the README | “I charged both controllers for the energy needed to bring the room and servers back to the same temperatures. The hybrid and the 25-degree rule finished about 0.009 kilowatt-hours apart on average.” |

## CV bullets

- Built a CPU-based digital twin of data centre cooling with coupled thermal balances, numerical conservation and convergence tests, and five-minute synthetic telemetry for workload, weather and equipment-fault scenarios.
- Trained and evaluated five forecasting approaches on chronological episodes. Achieved 0.066 °C synthetic room MAE at 30 minutes with a physics-guided residual model and measured 91.7% coverage for its nominal 90% interval.
- Implemented finite-action predictive cooling control with capacity, slew-rate and temperature constraints, calibrated uncertainty margins and innovation-triggered fallback. Tested 168 paired controller replays across four operating conditions.
- Delivered a typed FastAPI service, browser dashboard, non-root Docker image, dependency lock and CI workflow. Verified thermal balances, trained-model inference and published controller comparisons with automated tests exceeding 99% computational/backend statement coverage.

## LinkedIn announcement draft

I built ThermoAI to answer a question from thermal engineering with the tools of applied ML. When does learning improve a cooling decision?

I modelled a synthetic data centre as two coupled thermal masses, injected workload changes and equipment faults, and compared the controllers on identical disturbances. The physics-guided model reduced 30-minute room forecast error from 0.431 °C to 0.066 °C. A simple regression with the same engineered features reached 0.065 °C.

The control experiment changed how I interpret the energy result. A conventional rule with a warmer setpoint came within 0.06 kWh of hybrid control over a 12-hour healthy episode on average. The predictive controller also had to recognise when degradation made its forecasts unreliable.

ThermoAI brings together the parts of engineering I enjoy most: thermal modelling, numerical verification, model evaluation and software that lets another person reproduce the result. The dashboard, trained weights and experiment runner all work locally on a CPU.

## Skills and job evidence

| Role requirement | Evidence to show | Interview discussion |
|---|---|---|
| Applied AI / model selection | Forecast and feature ablation tables | Choose a fast, interpretable direct regressor if its observed error is comparable |
| Scientific ML / physical modelling | Energy balance, independent ODE integration and parameter sensitivity | Explain why unidentified conductance dominates under structural shift |
| Energy optimisation | Matched-target controller ablation and stored-energy metric | Distinguish gross electricity change from the effect of target temperature |
| Industrial diagnostics | Fault labels, causal innovations, false alarms and delay | Discuss recovery tails and weather changes that leave little residual |
| Research software engineering | Fixed seeds, held-out episodes, numeric artifacts, regeneration comparison | Reproduce an experiment on a colleague's machine |
| Backend / MLOps | OpenAPI contracts, packaging, lock, Compose, health and CI | Trace an input from request validation to the released figures |
| Remote technical communication | One-page case study, script and standalone technical report | Walk a reviewer from a claim to a reproducible command |

The feasibility note links representative job descriptions. The project demonstrates implementation and evaluation in simulation. Site commissioning, on-call operation and field energy savings would require separate evidence.
