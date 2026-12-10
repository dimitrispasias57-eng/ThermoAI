"""Receding-horizon, finite-action cooling control under scheduled disturbances."""

import numpy as np

from .data import WeatherLoad, rule
from .diagnostics import innovation_features, scores
from .models import HORIZON, Twin, features
from .physics import CAPACITY, DT, ROOM_MAX, ROOM_MIN, SERVER_MAX, Array, cooling, electrical, ramp


def controller(twin: Twin, strategy: str):
    if strategy not in ("rule", "physics", "hybrid"):
        raise ValueError(f"Unknown strategy {strategy}")
    low, high = np.array(twin.bundle["domain"])
    radius = np.array(twin.bundle["radius"]["hybrid"])
    targets = np.linspace(0, CAPACITY, 25)
    last_state = None
    smooth = np.zeros(2)
    hold_until = 0

    def choose(state: Array, i: int, previous: float, signal: WeatherLoad) -> tuple[float, bool]:
        nonlocal last_state, smooth, hold_until
        it, ambient = signal.it[i], signal.ambient[i]
        baseline = rule(state, it, ambient)
        if strategy == "rule":
            return baseline, False
        if strategy == "hybrid":
            if i == 0:
                smooth, hold_until = np.zeros(2), 0
            elif last_state is not None:
                last_input = features(
                    last_state[None, :], signal.it[i - 1], signal.ambient[i - 1], previous
                )
                error = state - twin.step(last_input, "hybrid")[0]
                row, smooth = innovation_features(error, smooth, state[0])
                params = twin.bundle["detector"]
                _, logit = scores(row[None, :], params)
                if logit[0] > params["thresholds"][1]:
                    hold_until = i + HORIZON
            last_state = state.copy()
        end = min(i + HORIZON, len(signal.it))
        planned = np.column_stack((signal.it[i:end], signal.ambient[i:end]))
        if strategy == "hybrid" and (
            i < hold_until
            or signal.missing[i].any()
            or np.any(planned < low[2:4])
            or np.any(planned > high[2:4])
            or np.any(state < low[:2])
            or np.any(state > high[:2])
        ):
            return baseline, True
        states = np.tile(state, (len(targets), 1))
        commands = np.full(len(targets), previous)
        cost = np.zeros(len(targets))
        feasible = np.ones(len(targets), dtype=bool)
        for h, (load, outdoor) in enumerate(planned):
            commands = ramp(targets, commands)
            x = features(states, load, outdoor, commands)
            if strategy == "hybrid":
                feasible &= np.all((x >= low) & (x <= high), axis=1)
            states = twin.step(x, strategy)
            margin = radius[h] if strategy == "hybrid" else [0.0, 0.0]
            feasible &= (
                (states[:, 0] + margin[0] <= ROOM_MAX)
                & (states[:, 0] - margin[0] >= ROOM_MIN)
                & (states[:, 1] + margin[1] <= SERVER_MAX)
            )
            cost += electrical(commands, cooling(commands, outdoor), outdoor) * DT / 3600
        # A terminal target discourages deferring all heat removal beyond the horizon.
        cost += 2.0 * (states[:, 0] - 25.0) ** 2
        if not feasible.any():
            return (CAPACITY if state[0] >= 25 or state[1] >= SERVER_MAX else baseline), True
        return float(targets[np.argmin(np.where(feasible, cost, np.inf))]), False

    return choose
