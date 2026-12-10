# Cooling electricity at matched thermal endpoints

The original 12-hour benchmark ended with different amounts of heat in the room and servers. To measure how much this affected the energy comparison, each controller handed its final state and actuator command to a common six-hour recovery procedure. After charging that electricity to each controller, the hybrid's mean advantage over a conventional 25 °C rule fell from **0.058 to 0.009 kWh per episode**.

| Controller | First 12 h (kWh) | Recovery 6 h (kWh) | Total 18 h (kWh) | Total violation minutes |
|---|---:|---:|---:|---:|
| Rule at 22 °C | 319.222 | 161.703 | 480.924 | 0.00 |
| Rule at 25 °C | 305.593 | 165.021 | 470.614 | 0.00 |
| Physics predictive | 303.023 | 165.454 | 468.477 | 4.29 |
| Hybrid predictive | 305.535 | 165.070 | 470.605 | 0.00 |

Values are means over the same 14 healthy synthetic scenarios. Electricity includes the compressor, fan and fixed auxiliary draw. The physics controller had the lowest mean electricity use and exceeded thermal limits during its active period. No strategy exceeded the sampled limits during recovery.

## How the endpoints were matched

1. Replay each release seed under each of the four frozen policies. For the three primary controllers, cross-check active-period electricity against the stored value for each seed. The release stored only the mean for the 25 °C rule, so check that mean separately.
2. Carry forward both latent temperatures and the last applied actuator command. Run 72 more five-minute intervals at 100 kW IT and 24 °C outdoor temperature. Use the same rule with ideal temperature observations and a 24 °C target for every recovery. Retain the original plant dynamics, capacity, ramp-rate limit, COP and fan model. Every run pays for the full six hours.
3. Check both thermal masses. At equilibrium the room is 24 °C, server-to-room transfer is 100 kW and the actuator supplies 100 kW of cooling. The server target follows from its load-dependent conductance. Each node must finish within 0.001 °C of equilibrium, and the per-seed spread in each terminal temperature must also be within 0.001 °C. Terminal commands must be within 0.001 kW of equilibrium. The permitted per-seed spread in stored heat is 0.001 kWh thermal.

All 56 replays passed. The largest pairwise stored-heat difference was **0.00000228 kWh thermal**. Each final node was within **0.00000056 °C** of its equilibrium target. Those small residuals describe numerical convergence inside this simulator.

## How uncertain is the energy difference?

Subtract each comparator's total electricity from the hybrid's total on the same seed. Resample those 14 paired differences with replacement 20,000 times and take percentiles 2.5 and 97.5 of the resampled means. An episode is the sampling unit. The table gives results in electrical kWh per 18-hour replay.

| Comparator | Hybrid minus comparator | Paired 95% bootstrap interval | Seeds with lower hybrid electricity |
|---|---:|---:|---:|
| Rule at 22 °C | −10.319 | [−10.847, −9.810] | 14/14 |
| Rule at 25 °C | −0.009 | [−0.314, +0.312] | 9/14 |
| Physics predictive | +2.128 | [+1.499, +2.793] | 0/14 |

The 22 °C rule ended the active period cooler and therefore needed less recovery electricity. It still used 10.319 kWh more than the hybrid across the full window. The 25 °C rule and hybrid were already close in thermal inventory. Their paired interval spans zero, and this experiment establishes no consistent energy winner between them.

This follow-up reuses the release cohort to isolate the effect of terminal heat. It adds no new field or holdout sites. The bootstrap describes variation across these selected synthetic scenarios. The absolute totals depend on the six-hour recovery duration and its fixed boundary conditions. Zero sampled violation minutes also allow different temperature trajectories inside the admissible range.

## Reproduction

```sh
uv run --frozen python experiments/matched_endpoint.py
uv run --frozen pytest -q tests/test_matched_endpoint.py
```

The first command writes a fresh JSON result to `experiments/output/matched_endpoint.json`. The tests independently check the six-hour equilibrium electricity, command continuity at handoff and rejection of unequal node temperatures with equal total heat. They also regenerate and compare every reported value against the [reference results](../benchmarks/matched_endpoint.json).
