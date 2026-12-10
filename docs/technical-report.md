# Thermal response, prediction and control in a synthetic data centre

**Technical report · ThermoAI 1.0**

An effective room and a bulk server mass provide enough state to ask whether a controller can defer cooling without violating a temperature envelope. This experiment separates three questions. Can a reduced model conserve energy? Can learned corrections predict its deliberately mismatched plant? Does forecast accuracy translate into lower-energy operation at comparable thermal service?

## Plant and measurement boundary

Let $T_s,T_r,T_o$ denote bulk server, effective room and outdoor temperatures. $P$ is scheduled IT power, $H$ is hidden fault heat, $Q$ is heat removed and $G$ is conductance. The balances in kW are

$$C_s \, dT_s/dt=P+H-G_{sr}(T_s-T_r)$$

$$C_r \, dT_r/dt=G_{sr}(T_s-T_r)+G_o(T_o-T_r)-Q.$$

The series resistance between server and room is $1/G_{sr}$. The envelope also exchanges heat with outdoors. Summing the equations cancels their internal transfer exactly. The room capacitance includes the enclosure, contents and fast-coupled building mass. Calibrating it to air alone would imply a different response time.

| Quantity | Synthetic plant | Forecast model or operating range |
|---|---:|---|
| Room capacitance | 11,100 kJ/K | 12,500 kJ/K nominal |
| Server capacitance | 4,800 kJ/K | 4,500 kJ/K nominal |
| Server-to-room conductance | 8.3 × [0.90 + 0.18 × clip((P+H)/140, 0, 1.5)] kW/K | 7.5 kW/K nominal |
| Envelope conductance | 1.1 kW/K | 0.9 kW/K nominal |
| Thermal command $u$ | 0–185 kW | Maximum change 18 kW every 300 s |
| Delivered cooling | $Q=u\,d(T_o)\,\eta$ | Nominal forecast assumes $Q=u$ |
| Outdoor derating $d$ | clip(1 − 0.006 × max($T_o$ − 25, 0), 0.72, 1) | Healthy efficiency factor $\eta=1$ |
| Effective COP | clip(4.6 − 0.055 × ($T_o$ − 18), 2.2, 5.6) | Electrical kW = $Q$/COP + 2.5 + 9 × ($u$/185)³ |
| Scenario limits | Room 18–27 °C, server ≤50 °C | Illustrative bounds on bulk states |
| Noise and dropout | Independent Gaussian SD 0.09 / 0.12 °C, room / server | 2.5% missing probability per channel and sample |
| Workload and climate | 100 kW base with ±24 kW diurnal, ±18 kW hourly and Gaussian SD 2 kW fluctuations | API load factor 0.65–1.45, outdoor offset −10 to +15 °C |

The base ambient is 19 °C with seasonal amplitude 10 °C and diurnal amplitude 5 °C. All tabulated plant parameters are design assumptions. Initial room temperature is 23 °C. Initial server temperature adds IT power divided by the plant's reference conductance. The fan and auxiliary term charges electricity at zero thermal command. Compressor electricity falls with delivered capacity during a fault. A measured chiller map could behave differently.

Electrical energy is the sum of interval-average power times 300/3600 hours. The episode PUE proxy is $(E_{IT}+E_{cool})/E_{IT}$. Hidden fault heat is an unmetered thermal disturbance. The boundary omits lighting, UPS losses and other facility services. Formal facility PUE normally uses total annual energy. [US DOE / NREL best practices guide, 2024](https://www.energy.gov/sites/default/files/2024-07/best-practice-guide-data-center-design.pdf)

## Numerical verification

The explicit midpoint rule first estimates a half-step state and then applies both flux balances at that state for the whole interval. Inputs are constant over the interval. This gives a discrete conservation identity with envelope flux evaluated at the midpoint. The energy test checks absolute agreement within $10^{-8}$ kJ on a representative non-equilibrium step. A separate test assembles the governing ODE independently and integrates it with adaptive SciPy RK45 at tight tolerances. Halving the step from 150 to 75 to 37.5 s reduces the global error by a factor exceeding 3.8 on each refinement. Both tests verify numerical implementation. Parameter identification requires physical measurements.

## Experimental design

Forty healthy commissioning episodes fit the forecast models. Fourteen later episodes calibrate the per-horizon error bands. Fourteen additional episodes with indices 240 through 292 in strides of four form the final test cohort. Each covers 12 hours. Commissioning applies setpoints spanning 21–26 °C with sinusoidal command excitation. Controller replays replace this policy. Development seeds 54–67 and 120–133 informed engineering revisions and are excluded from final scoring.

Forecast fitting uses complete adjacent noisy measurement pairs. Evaluation starts from causally held noisy sensors and compares against latent plant states. Each of the 1,946 six-step test origins has a known exogenous schedule and recorded future command sequence. These retrospective **conditional** forecasts test state-transition fidelity. The recorded actions can reflect the commissioning controller's later feedback. Live dashboard forecasts instead hold the current command. Both settings assume known future workloads and weather. Overlapping forecast windows are correlated.

Persistence holds both states fixed. The nominal model integrates the balances. Direct ridge and the 16-unit tanh network learn state increments. Hybrid ridge learns the residual relative to a nominal physics step using standardised states, power, weather, command, load-dependent transfer and command × positive ambient excess. Ridge uses L2 penalty 2. The neural network uses full-batch L-BFGS. A separate ridge ablation has the hybrid's features and a direct increment target. Numeric JSON contains coefficients, transformations, bounds, detector thresholds and interval radii.

## Forecast results

| Model | 5 min room MAE | 30 min room MAE | 30 min server MAE | Worst 30 min room error | One-step inference¹ |
|---|---:|---:|---:|---:|---:|
| Persistence | 0.172 | 0.816 | 0.866 | 2.250 | 0.36 µs |
| Physics | 0.203 | 0.431 | 1.218 | 1.542 | 16.70 µs |
| Ridge | 0.064 | 0.107 | 0.089 | 0.592 | 3.35 µs |
| Neural | 0.061 | 0.073 | 0.065 | 0.363 | 5.18 µs |
| Hybrid | 0.060 | 0.066 | 0.060 | 0.307 | 25.92 µs |
| Feature-matched ridge | 0.060 | 0.065 | 0.059 | 0.309 | 9.38 µs |

Errors are °C. ¹ Average of 500 warmed calls at batch size one on the reference Windows CPU runtime, excluding feature assembly, serialisation and HTTP. Machine timings vary. The machine-readable report includes RMSE, errors at 15 minutes, maximum absolute errors for both states and raw per-controller outcomes. [Benchmark](../src/thermoai/artifacts/benchmark.json)

The synthetic equations favour physically chosen interactions. On normal operation the feature-matched direct model edges out the hybrid. Adding 13 °C to ambient and 22% to workload produces 30-minute room MAEs of 0.066 °C hybrid, 0.067 °C feature-matched ridge and 0.139 °C neural. This stresses boundary inputs while preserving plant structure. Reducing the true server conductance by 20% changes that conclusion about robustness. Hybrid room MAE rises to 0.876 °C and server MAE to 1.997 °C. The sensitivity sweep varies four physical parameters by ±20% individually. It reveals a stronger dependence on identifying heat transfer than on precise capacitance in these episodes.

The nominal 90% bands use the calibration set's 90th percentile absolute errors separately for each horizon and state. Held-out 30-minute hybrid coverage was 91.7% for room and 90.3% for server. They are empirical marginal bands. Joint six-step coverage, conditional safety and coverage under changed plant parameters require separate evidence.

### Forecasts as displayed in the dashboard

The dashboard holds the last applied cooling command. To test that exact plan, we branched the synthetic plant from its true room and server states at each origin and requested a six-step forecast through the API using the held, noisy sensor readings available at that instant. The branch and forecast received the same fixed command and scheduled weather and IT load. Only the reference branch received the actual equipment efficiency. Future feedback commands and future observed states were excluded. We used the default hybrid controller to reach each origin.

Each of the 14 release seeds contributed eight non-overlapping 30-minute windows from hours 4–8. The healthy and failure runs used identical clock times and exogenous schedules. During the failure windows, cooling capacity was reduced by 90%.

| Operating condition | Room MAE at 30 min | Server MAE at 30 min | Room inside nominal 90% interval | Room-holding load bias |
|---|---:|---:|---:|---:|
| Healthy | 0.048 °C | 0.051 °C | 109/112 | −13.39 kW thermal |
| Active capacity failure | 18.406 °C | 13.589 °C | 0/112 | +47.60 kW thermal |

Load bias is forecast minus reference. The reference is the positive instantaneous heat extraction required to hold the final room temperature under the detailed plant's balance. The displayed estimate uses the nominal conductances at the predicted state. Accurate healthy temperature forecasts still underestimated holding load in this sample. The equipment detector and forecast serve different purposes: an active alarm marks a forecast that can become unreliable. A missed alarm can leave that warning absent. These estimates apply to the specified simulation, operating policy and hours. [Per-seed results](../benchmarks/dashboard_forecast.json) · [Reproduction script](../experiments/dashboard_forecast.py)

## Controller comparison

The predictive controllers enumerate 25 requested capacities at each decision, simulate six ramp-limited steps toward each capacity, and apply the first action of the lowest-cost feasible sequence. Cost is predicted electrical kWh plus 2 kWh/K² times squared terminal room deviation from 25 °C. Both enforce temperature limits on predictions. The hybrid tightens them using calibrated radii, screens candidate features against the training ranges and checks measured innovations. A learned alarm holds the conservative rule for six steps after the latest alarm. Missing channels and out-of-domain observations also select fallback. Infeasibility invokes maximum capacity at high temperature or the rule at lower temperature. The rule includes workload feedforward, envelope compensation and proportional correction to 22 °C. Ramp limits always apply. These are finite-action receding-horizon controllers. [Rawlings, Mayne and Diehl, *Model Predictive Control*](https://sites.engineering.ucsb.edu/~jbraw/mpc/)

| Operating case | Rule kWh / violation min | Physics predictive | Hybrid predictive |
|---|---:|---:|---:|
| Healthy | 319.22 / 0.00 | 303.02 / 4.29 | 305.53 / 0.00 |
| Degradation | 327.01 / 0.00 | 311.31 / 227.86 | 318.67 / 1.07 |
| Heatwave | 357.74 / 0.00 | 339.60 / 80.00 | 346.30 / 0.00 |
| Capacity failure | 318.15 / 336.07 | 306.22 / 352.14 | 308.10 / 347.50 |

Values are means over matched 12-hour episodes. Each controller receives the same scheduled disturbances, initial state and additive sensor-noise realisation. Violation time counts sampled intervals ending outside any limit, once per interval. Severe capacity loss makes thermal feasibility unattainable for sustained periods. Reduced electricity in these cases can coincide with a large unmet thermal load.

The hybrid's mean healthy cooling electricity is 4.29% below the 22 °C rule. Changing the rule setpoint to 25 °C yields 305.59 kWh, within 0.06 kWh of the hybrid. Mean changes in stored heat are −3.62 kWh thermal for the 22 °C rule, +9.56 for the 25 °C rule and +9.77 for the hybrid. The finite episode ends with different thermal inventories. These results support investigating setpoints before attributing any energy benefit to learning. Mean healthy replay cost including simulation was 0.04, 0.39 and 0.55 ms per step respectively for rule, physics and hybrid.

## Diagnostics

Injected middle-third events reduce delivered capacity by 29% or 90%, add 46 kW hidden heat, bias the room sensor by +3.2 °C, or raise ambient by 13 °C. A statistical detector thresholds the largest standardised absolute instantaneous or smoothed innovation. A balanced logistic classifier also sees disagreement between residuals and upper room-limit exceedance. Both use a healthy calibration 99th-percentile score threshold. Training faults use only training seeds. Alarm text identifies the strongest standardised indicator and should be interpreted as a symptom.

| Event | Learned events detected | Learned sample recall | Median delay | Statistical sample recall |
|---|---:|---:|---:|---:|
| Cooling degradation | 14/14 | 99.6% | 5 min | 95.8% |
| Abnormal heat | 14/14 | 100% | 5 min | 100% |
| Sensor bias | 14/14 | 100% | 5 min | 100% |
| Capacity failure | 14/14 | 100% | 5 min | 100% |
| Heatwave | 5/14 | 1.0% | 105 min among detections | 0.6% |

Healthy false alarm rates were 0.74% learned and 0.45% statistical per interval. Recovery periods after faults count as negative labels even when the plant is still cooling. This raises measured false alarms, especially after failures. A known change in outdoor temperature often leaves little innovation. A separate weather alarm would address a different monitoring question.

## Validation boundary

A follow-up on the same healthy cohort added a common metered recovery to match both terminal temperatures. Hybrid and 25 °C conventional control differed by 0.009 kWh over the combined 18 hours. The paired interval spans zero. [Matched-endpoint experiment](matched-endpoint.md)

Both the plant and nominal model belong to the same reduced-order family. There is no CFD or instrumented-site validation, continuous-time safety guarantee, actuator wear model or independently forecast weather. A useful next experiment would compare the same controllers with the same thermal endpoint inside a higher-fidelity simulator, then identify conductance from measured step responses before attempting a site-specific forecast.
