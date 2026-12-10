# Learning and technical interview guide

## Trace one observation through the system

1. Open `physics.py` and draw the server and room as two boxes. Draw the internal heat flux once. It leaves one box and enters the other. Track power in kJ/s and storage in kJ/K.
2. In `data.py`, locate the loop that constructs the measurement, chooses the command and advances the plant. At time $k$, the controller sees held observations and the authorised weather/load schedule. Ground truth and hidden fault variables drive the scoring plant.
3. In `models.py`, inspect a feature row in room, server, IT, ambient, command order. Both forecast outputs are temperatures. The ridge or neural network predicts a change. The hybrid predicts a correction to the nominal next state. Run the example forecast and vary the command by 10 kW.
4. In `control.py`, follow a candidate toward its target under the slew limit. Every five minutes the controller makes a new plan. Check the feasibility mask before looking at the cost. The previous command is the applied, ramp-limited command.
5. In `diagnostics.py`, compare a measured state with the hybrid forecast from the previous measurement. Inspect instantaneous error and its exponentially weighted history. The guard and retrospective alarm history share the same feature construction.
6. In `api.py`, inspect the difference between the scenario route and the conditional forecast route. The first generates a complete experiment. The second accepts its initial measurement and future inputs from the caller. In the browser, replay moves the cursor through an already simulated episode.

## Technical questions and answers

### Why start with two thermal masses?

One state could model room drift but would have to collapse the workload-to-room lag into an arbitrary delay. Here IT power first increases the server's stored energy. Heat transfer to the room depends on the evolving temperature difference. Two balances expose both time scales and make conservation testable. Additional states would need observations or justified fixed parameters. The present system cannot resolve hot-aisle recirculation.

### How do you know the numerical method works?

I check the discrete change in stored energy against integrated external flux. Conservation alone would also hold for some inaccurate time steppers, so I separately compare trajectories against an independently assembled, tolerance-controlled ODE solution. Halving the time step gives the error reduction expected from a second-order method. Neither check identifies a real site's capacitance.

### Where can leakage enter a simulator benchmark?

Randomly splitting adjacent windows gives the learner access to near-identical state histories. I separate complete chronological episodes, fit scaling on training rows, calibrate on later episodes and reset rollout state only at the origin. Forecasts are conditional on future prescribed inputs. Retrospective commands from a feedback controller can encode information about future disturbances. For the live demonstration I hold the current command to make this distinction visible.

### What did the hybrid learn?

The nominal step misses load-dependent server heat transfer and warm-weather cooling derating. A residual regression can correct systematic next-state error using physically meaningful interaction terms. The feature-matched direct regression reaches essentially the same accuracy and runs faster. This simulator supports using those features. It offers weak evidence for extra benefit from the residual formulation itself.

### Is the uncertainty band a safety guarantee?

It measures the distribution of absolute errors on healthy calibration runs separately at each horizon and for each state. For a nominal 90% band, held-out hybrid room coverage at 30 minutes was 91.7%. A region with good average coverage can still undercover particular operating conditions. Serial dependence and multi-step constraints complicate joint reliability. An online guard checks training support and prediction errors before relying on the optimiser.

### What exactly does the optimiser solve?

It considers 25 capacity targets, ramps commands toward each target, propagates temperatures over six intervals, discards violations and minimises electrical energy plus a terminal temperature cost. Applying only the first action gives feedback at the next sample. Enumerating this restricted family makes cost and constraints easy to inspect. A continuous or multi-move optimiser could find cheaper trajectories at increased computational and validation cost.

### Did the AI save energy?

Healthy hybrid consumption averaged 305.53 kWh, compared with 319.22 kWh for the 22 °C conventional rule. The warmer 25 °C rule used 305.59 kWh with the same observed violation time. I then metered a common six-hour recovery to match room and server temperatures. Across 14 paired scenarios, hybrid minus warm-rule electricity averaged −0.009 kWh, with a 95% bootstrap interval of −0.314 to +0.312 kWh. This leaves little basis for claiming incremental AI energy savings. Metered data from another plant would test whether the result transfers. [Experiment details](matched-endpoint.md)

### Why does physics-only control sometimes violate constraints?

The optimizer checks the forecast model. That nominal model underestimates some realisations of the synthetic plant's heat retention and hot-weather cooling derating. A mathematically feasible nominal trajectory can lead to actual violations. During a major equipment failure, available capacity is physically insufficient even if the commanded value is maximal. The correct action at a real site could require load shedding or redundant equipment, which this demonstrator does not model.

### Which anomalies are hardest to see?

A large unexpected heat source or lost cooling generates persistent positive innovations. A sensor bias can also change the apparent innovation, so an alarm explains the symptom without uniquely identifying its cause. Weather is an observed input. A heatwave can be accurately predicted and leave little residual even while operational risk rises. Detection metrics therefore distinguish injected fault classes and separate sample recall from event delay.

### How would you move toward a real installation?

Start with synchronised IT power, delivered heat, temperatures, weather and command histories. Confirm units, metering boundaries and sensor placement. Identify conductances and capacitances across exciting load conditions. Validate on different seasons and maintenance periods, compare against the existing controller and run a read-only shadow trial. Unmodelled dynamics, missing measurements and equipment protection logic should determine whether any subsequent control trial is justified.

### Why keep the application stateless?

A seed and scenario fully define a replay. Request-scoped policies contain their own state, while workers share immutable model parameters. Numeric JSON avoids executing a serialised estimator. A package includes browser assets, weights and the benchmark so local and container clients see the same release. A database becomes useful when recording user-owned experiments or handling live telemetry.

## Short exercises

- Export seed 240 twice and compare the ordered rows. Replace normal operation with sensor bias. Identify the first affected transition and the first biased observation.
- At a fixed initial state, request a six-step forecast under two cooling commands. Explain the immediate room response and slower server response from the two balances.
- Inspect the feature-matched ablation under altered outdoor temperature, then the conductance sensitivity sweep. Explain why extrapolating inputs is easier here than changing the plant itself.
- Select a failure in the dashboard and read the energy and violation columns together. Locate the alarm time, the replay cursor and the full-episode window before interpreting a number.
