"""Receding-horizon, finite-action cooling control under scheduled disturbances."""

import numpy as np

from .data import WeatherLoad, rule
from .models import HORIZON, Twin, features
from .physics import CAPACITY, DT, ROOM_MAX, ROOM_MIN, SERVER_MAX, Array, cooling, electrical, ramp


def controller(twin: Twin, strategy: str):
    if strategy not in ("rule", "physics", "hybrid"):
        raise ValueError(f"Unknown strategy {strategy}")
    low, high = np.array(twin.bundle["domain"])
    radius = np.array(twin.bundle["radius"]["hybrid"])
    targets = np.linspace(0, CAPACITY, 25)

    def choose(state: Array, i: int, previous: float, signal: WeatherLoad) -> tuple[float, bool]:
        it, ambient = signal.it[i], signal.ambient[i]
        baseline = rule(state, it, ambient)
        if strategy == "rule":
            return baseline, False
        end = min(i + HORIZON, len(signal.it))
        planned = np.column_stack((signal.it[i:end], signal.ambient[i:end]))
        if strategy == "hybrid" and (signal.missing[i].any() or np.any(planned < low[2:4]) or
                                     np.any(planned > high[2:4]) or np.any(state < low[:2]-2)
                                     or np.any(state > high[:2]+2)):
            return baseline, True
        states = np.tile(state, (len(targets), 1))
        commands = np.full(len(targets), previous)
        cost = np.zeros(len(targets))
        feasible = np.ones(len(targets), dtype=bool)
        for h, (load, outdoor) in enumerate(planned):
            commands = ramp(targets, commands)
            states = twin.step(features(states, load, outdoor, commands), strategy)
            margin = radius[h] if strategy == "hybrid" else [0.0, 0.0]
            feasible &= ((states[:, 0] + margin[0] <= ROOM_MAX) &
                         (states[:, 0] - margin[0] >= ROOM_MIN) &
                         (states[:, 1] + margin[1] <= SERVER_MAX))
            cost += electrical(commands, cooling(commands, outdoor), outdoor) * DT / 3600
        # A terminal target discourages deferring all heat removal beyond the horizon.
        cost += 2.0 * (states[:, 0] - 25.0) ** 2
        if not feasible.any():
            return (CAPACITY if state[0] >= 25 or state[1] >= SERVER_MAX else baseline), True
        return float(targets[np.argmin(np.where(feasible, cost, np.inf))]), False

    return choose

