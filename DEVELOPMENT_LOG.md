# Development log

## Scope and feasibility

Created an isolated repository. Selected a CPU path and deterministic scenario replays. Established chronological episode splits, energy accounting and independent numerical verification as release gates.

## Plant and experiment checkpoint

Nine physical and scenario tests passed, including a separately assembled SciPy reference integration. Trained five forecasting methods and a feature-matched ablation. Added conditional forecast intervals, paired constrained-control trials, a matched-setpoint ablation, innovation alarms and one-at-a-time parameter sensitivity.

## Interface and design review

The first desktop and mobile browser smoke run passed. The initial benchmark used development seeds 54–67. The dashboard exposed a mismatch between commissioning temperatures and the predictive controller's regular operating temperature. Widened commissioning setpoints to 21–26 °C and restricted admissible hybrid candidates to the observed training feature ranges. Reserved later seeds 120–133 for final reporting. Added a positive room-holding load estimate to each forecast. Final evaluation uses the same fixed model choices for all release scenarios.

