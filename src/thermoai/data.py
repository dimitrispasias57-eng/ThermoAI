"""Paired disturbances and replayable, chronological synthetic episodes."""

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Callable

import numpy as np

from .physics import DT, PLANT, Array, Plant, advance, cooling, electrical, ramp

FAULTS = ("degradation", "heat_surge", "sensor_bias", "failure", "heatwave")
SPLITS = {"train": range(40), "validation": range(40, 54), "test": range(240, 296, 4)}
EPOCH = date(2021, 1, 1)


@dataclass
class WeatherLoad:
    seed: int
    day: date
    it: Array
    ambient: Array
    extra_heat: Array
    efficiency: Array
    bias: Array
    noise: Array
    missing: np.ndarray
    active: np.ndarray
    fault: str
    excitation: Array


def inputs(
    seed: int, n: int = 144, fault: str = "normal", load: float = 1.0, offset: float = 0.0
) -> WeatherLoad:
    if fault not in ("normal", *FAULTS):
        raise ValueError(f"Unknown scenario {fault}")
    rng = np.random.default_rng(seed)
    day = EPOCH + timedelta(days=(seed % 20000) * 11)
    t = np.arange(n) * DT / 3600
    phase = rng.uniform(0, 2 * np.pi)
    persistent = np.interp(
        t, np.arange(0, t[-1] + 1.1, 1), rng.uniform(-18, 18, len(np.arange(0, t[-1] + 1.1, 1)))
    )
    it = load * (100 + 24 * np.sin(t * np.pi / 6 + phase) + persistent + rng.normal(0, 2, n))
    ambient = (
        offset
        + 19
        + 10 * np.sin(2 * np.pi * (day.timetuple().tm_yday - 100) / 365.25)
        + 5 * np.sin(t * np.pi / 12 + phase)
    )
    active = (np.arange(n) >= n // 3) & (np.arange(n) < 2 * n // 3) & (fault != "normal")
    extra_heat = active * (46.0 if fault == "heat_surge" else 0)
    efficiency = 1 - active * {"degradation": 0.29, "failure": 0.9}.get(fault, 0)
    bias = active * (3.2 if fault == "sensor_bias" else 0)
    ambient = ambient + active * (13 if fault == "heatwave" else 0)
    return WeatherLoad(
        seed,
        day,
        it,
        ambient,
        extra_heat,
        efficiency,
        bias,
        rng.normal(0, [0.09, 0.12], (n + 1, 2)),
        rng.random((n + 1, 2)) < 0.025,
        active,
        fault,
        21 * np.sin(t * 1.8 + phase) + 7 * np.sin(4.1 * t),
    )


def rule(state: Array, it: float, ambient: float, setpoint: float = 22.0) -> float:
    return float(it + 1.05 * (ambient - state[0]) + 13.0 * (state[0] - setpoint))


@dataclass
class Episode:
    inputs: WeatherLoad
    truth: Array
    observed: Array
    command: Array
    demand: Array
    power: Array
    fallback: np.ndarray


Policy = Callable[[Array, int, float, WeatherLoad], tuple[float, bool]]


def simulate(
    signal: WeatherLoad, policy: Policy | None = None, excite: bool = False, plant: Plant = PLANT
) -> Episode:
    n = len(signal.it)
    truth, observed = np.empty((n + 1, 2)), np.empty((n + 1, 2))
    truth[0] = [23, 23 + signal.it[0] / plant.conductance]
    command, demand, power = np.empty(n), np.empty(n), np.empty(n)
    fallback = np.zeros(n, dtype=bool)
    previous = float(np.clip(signal.it[0], 0, 185))
    held = np.array([23.0, 35.0])
    commissioning_target = 21.0 + signal.seed % 6 if excite else 22.0
    for i in range(n + 1):
        measured = truth[i] + signal.noise[i]
        # Bias at the end of the diagnosed transition is visible at i+1.
        measured[0] += signal.bias[i - 1] if i else 0
        observed[i] = held = np.where(signal.missing[i], held, measured)
        if i == n:
            break
        it, ambient = signal.it[i], signal.ambient[i]
        if policy:
            target, fallback[i] = policy(held, i, previous, signal)
        else:
            target = rule(held, it, ambient, commissioning_target) + (
                signal.excitation[i] if excite else 0
            )
        command[i] = previous = float(ramp(target, previous))
        demand[i] = cooling(previous, ambient, signal.efficiency[i], plant.detailed)
        power[i] = electrical(previous, demand[i], ambient)
        truth[i + 1] = advance(
            truth[i], it + signal.extra_heat[i], ambient, previous, plant, signal.efficiency[i]
        )
    return Episode(signal, truth, observed, command, demand, power, fallback)
