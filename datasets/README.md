# Synthetic telemetry

Each episode starts at 00:00 on 2021-01-01 + 11 × episode index days for the benchmark indices. Train uses indices 0–39, calibration 40–53 and testing 240, 244, …, 292. Each has 144 five-minute power intervals and 145 state samples. Independent seeded noise, phase and hourly workload perturbations are generated per episode. Weather includes seasonal and diurnal components. Chronological separation leaves gaps between episodes. Generate a CSV with the experiment CLI described in the README.

Thermal state order is effective room temperature then bulk server temperature (°C). Neither resolves the hottest chip or inlet. IT and ambient are scheduled inputs, command is requested thermal kW, demand is delivered cooling kW, power is cooling electricity kW. Test targets are latent plant temperatures. Features use noisy observations with per-channel causal last-value hold and fixed commissioning defaults. Missing flags survive imputation. Fault onset and end label the affected **interval**. Hidden heat, efficiency and bias are reserved for simulation and scoring. Sensor-bias labels refer to the measurement at the end of the interval.

All samples are generated, with no external telemetry or proprietary material. Simulation assumptions are illustrative. Data exported by this project may be reused under the repository MIT licence.

