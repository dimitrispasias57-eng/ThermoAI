# A first run with ThermoAI

Imagine your laptop getting warm when you play a game. Now imagine a room full of busy computers. ThermoAI lets you play out a day in a pretend version of that room. You can try different ways of cooling it and see how much electricity each one uses.

**Where does the AI help?** The computer program has practiced on pretend days. It makes a temperature guess using heat rules, then uses what it learned from past mistakes to improve the guess. The cooling controller tries several settings in the pretend room before choosing one. You can replay the same day to see what happens if the cooler loses power.

**How did we check it?** Think of heat as blocks. If the computers make ten blocks and the cooler carries away seven, three should stay inside when no heat crosses the walls. We check that the heat adds up. We also give the same room to a second calculator and compare temperatures. Finally, we ask the AI to guess **before** showing it what happened. It guessed well on healthy pretend days and sometimes missed by many degrees when cooling failed. Checking a real room would take real thermometer and electricity readings.

## Try the same day twice

1. Choose **Normal operation**, **Hybrid predictive**, seed **57**, workload multiplier **1.0** and outdoor temperature offset **0 °C**. Select **Run simulation**. The seed identifies a repeatable day. Keep it fixed to compare strategies under the same underlying workload and weather schedule.
2. Move the replay slider to **06:00**. The room sensor reads **24.77 °C**. The system is removing **123.3 kW** of heat and drawing **32.7 kW** of electricity to do so. The cooling electricity total since the start is **127.6 kWh**. At a constant 32.7 kW, another five minutes would use about **2.73 kWh** (32.7 × 5 ÷ 60).
3. Open **Strategy comparison**. It compares all three controllers over the full 12 hours, even while the replay is at 06:00. In this example all three record **0 minutes** outside the limits. The physics controller uses **299.8 kWh**, the hybrid **301.7 kWh**, and the rule-based controller **315.6 kWh**.
4. Change only the scenario to **Cooling failure** and rerun. The physics controller uses the least cooling electricity, **302.1 kWh**, but spends **360 minutes** outside the limits. The rule-based controller uses **313.9 kWh** and spends **340 minutes** outside. None keeps the facility within bounds throughout this failure. Read violation time before choosing a controller on energy use.

## What goes into a run

The simulator advances in five-minute steps. IT equipment consumes electricity and releases heat. Heat flows from the server equipment into the room, the room exchanges heat with the outdoors, and the cooling plant removes heat from the room. ThermoAI tracks the heat stored in both the servers and the room, so their temperatures can change at different rates. The cooling plant also consumes electricity to run its compressor and fans.

| Setting | What changes |
|---|---|
| Workload multiplier | How hard the servers work. At 1.20 they draw 20% more IT power than at 1.00 under the same schedule. |
| Outdoor offset | A shift applied to the outdoor temperature schedule. An offset of +5 °C makes the day five degrees warmer. |
| Normal operation | Equipment is healthy. Simulated sensor noise and occasional missing samples still occur. |
| Cooling degradation / Cooling failure | Cooling capacity falls by 29% / 90% during the middle third of the episode. On a 12-hour run that is 04:00–08:00. |
| Heat surge | An extra 46 kW of heat enters during the event. The normal IT workload reading does not show this extra source. |
| Sensor bias | The room sensor reads 3.2 °C too high during the event. A jump in a reading can therefore have a different cause from an actual jump in temperature. |
| Heatwave | Outdoor temperature rises by 13 °C during the event. |

The **controller** chooses how much cooling to request. **Rule-based** adjusts cooling around a 22 °C room target. **Physics predictive** looks 30 minutes ahead with simplified heat equations and compares possible cooling commands. **Hybrid predictive** adds a correction learned from simulated data and allows for forecast uncertainty. Both predictive controllers consider electricity and how close the room will finish to 25 °C. Equipment capacity and limits on how quickly it can change output affect how much cooling it delivers.

## How to read the overview

| On screen | How to read it |
|---|---|
| Room sensor / Server sensor / Outdoor air | The first two are measured temperatures of the simulated room and bulk server equipment. Outdoor air is the surrounding temperature. The project uses an 18–27 °C room range and a 50 °C upper limit for the server. These limits are assumptions for this exercise. |
| Heat removed now · kWₜₕ | Heat the equipment is actually removing at this moment. The subscript “th” means thermal. Actual removal can fall below the controller’s request during a failure. |
| IT power / Cooling power now · kW | Two separate electricity draws at the replay time, one for computing and one for cooling. |
| Cooling energy so far · kWh | Cooling energy accumulated from the start to the replay time. Power in kW multiplied by hours gives energy in kWh. The small lines on the cards show recent trends. |
| PUE proxy | (IT energy + cooling electricity) ÷ IT energy so far. A value of 1.232 means cooling used 0.232 kWh for each 1 kWh used by IT. A measured whole-site PUE would include other facility loads. |
| Sensor sample complete / Missing channel | A complete sample has fresh readings for all sensor channels. When a channel is missing, its previous reading is carried forward. |
| Fallback command | The controller used a backup action for that step. Missing data, an alarm, or the absence of an acceptable predicted action can trigger it. |

## How to read the temperature forecast

The solid line shows recent room sensor readings. The vertical marker is the replay time. The dashed line asks what would happen over the next 30 minutes **if the current cooling command stayed fixed** and the scheduled workload and weather occurred. During replay the controller gets to choose a new command every five minutes, so the subsequent solid line can take a different path.

The horizontal line marks the **27 °C upper room limit**. The shaded band shows the **expected range with healthy equipment**, calibrated with a target of 90% coverage. Coverage means the fraction of checked readings that landed inside the band. During a failure the band can miss badly. A warning above the chart names the active simulated event. A sensor alarm means the detector saw an unusual reading. **Nominal room-holding load** estimates how much heat a healthy system would need to remove to hold the predicted room temperature steady at the indicated future time.

The **forecast model** menu changes the prediction drawn on the chart. To change the decisions that produced the episode, choose a **controller** and rerun.

| Forecast model | What it assumes or learns |
|---|---|
| Persistence | Carries the current temperatures forward. A simple baseline for judging the other forecasts. |
| Physics only | Predicts temperature changes using simplified heat balances. |
| Ridge | Learns a linear relationship between inputs and temperature changes from simulated examples. |
| Neural network | Learns a nonlinear relationship from simulated examples. |
| Hybrid forecast | Starts with the physics prediction and learns a correction for its recurring errors. |
| Feature-matched ridge (performance table) | A comparison model that learns directly from the same engineered inputs used by the hybrid. |

## How to read the comparison and alarms

**Strategy comparison** covers the whole episode. *Time outside limits* counts five-minute intervals when either simulated temperature ends outside its allowed limits. *Cooling energy used* totals the cooling system’s electricity, and *delivered cooling* in kWhₜₕ totals the heat carried away. *Fallback steps* counts decisions that used the backup action. A lower electricity total is meaningful alongside the temperatures a strategy maintained.

**Forecast performance** shows results from a separate evaluation on simulated days held out of training. Changing the replay seed leaves this table fixed. *Room MAE* is the average size of a room temperature error in degrees, ignoring its direction. *Server RMSE* gives extra weight to large server temperature misses. *Hot / high-load MAE* repeats the room error check under warmer, busier conditions. Smaller errors are better. For *room coverage*, compare the observed percentage with the band’s 90% target.

**Alarm history** shows the eight most recent alerts through the selected replay time. A prediction error, sometimes called a *residual*, is the gap between a reading and its predicted value. A large or persistent gap can trigger an alert. Read each alert as a symptom. Several different simulated faults can produce a hot room.

## How the calculations are checked

- **Heat conservation.** If the servers release 100 kW, cooling removes 90 kW, and outdoor heat exchange is negligible, 10 kW remains. In five minutes that adds 0.83 kWh of heat to the room and servers together. An automated test checks the change in stored heat against the net heat entering in a step, including outdoor exchange. [Physics tests](https://github.com/dimitrispasias57-eng/ThermoAI/blob/v1.0.2/tests/test_physics.py)
- **Independent temperature calculation.** A test writes out the same heat equations separately and solves them with SciPy. In its ten-minute example, halving the integration step reduced the combined temperature error by more than a factor of 3.8. For the same example, using the dashboard’s five-minute step gives a final room temperature of 24.34 °C versus 24.44 °C with the reference solver, and a server temperature of 37.73 °C versus 37.51 °C. These differences describe one case. [Solver comparison and inputs](https://github.com/dimitrispasias57-eng/ThermoAI/blob/v1.0.2/tests/test_physics.py)
- **Electricity arithmetic.** A separate audit adds up five-minute power readings and recalculates cooling energy and the PUE proxy from the API output across six scenarios and three controllers. [Audit results](https://github.com/dimitrispasias57-eng/ThermoAI/blob/v1.0.2/docs/audit.md) · [Audit calculation](https://github.com/dimitrispasias57-eng/ThermoAI/blob/v1.0.2/experiments/audit_api.py)
- **Forecast accuracy.** The 30-minute hybrid forecast averaged **0.048 °C** of room error in 112 healthy simulated windows. During active severe cooling failure it averaged **18.406 °C**. The healthy-calibrated band contained **109 of 112** healthy room outcomes and **0 of 112** failure outcomes. These results test predictions against the simulator. Establishing accuracy for an actual facility would require measured workload, temperatures, cooling output and electrical use, including a separate period for testing after calibration. [Technical report](https://github.com/dimitrispasias57-eng/ThermoAI/blob/v1.0.2/docs/technical-report.md) · [Forecast benchmark](https://github.com/dimitrispasias57-eng/ThermoAI/blob/v1.0.2/benchmarks/dashboard_forecast.json)
