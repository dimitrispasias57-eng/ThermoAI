"""Lumped thermal balances in kW, kJ/K, seconds and degrees Celsius."""

from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray

Array = NDArray[np.float64]
DT = 300.0
CAPACITY = 185.0
RAMP = 18.0
ROOM_MIN = 18.0
ROOM_MAX = 27.0
SERVER_MAX = 50.0


@dataclass(frozen=True)
class Plant:
    room_c: float = 12500.0
    server_c: float = 4500.0
    conductance: float = 7.5
    envelope: float = 0.9
    detailed: bool = False


NOMINAL = Plant()
PLANT = Plant(room_c=11100, server_c=4800, conductance=8.3, envelope=1.1, detailed=True)


def cooling(
    command: ArrayLike, ambient: ArrayLike, efficiency: float | Array = 1.0, detailed: bool = True
) -> Array:
    derate = (
        np.clip(1 - 0.006 * np.maximum(np.asarray(ambient) - 25, 0), 0.72, 1) if detailed else 1
    )
    return np.clip(command, 0, CAPACITY) * derate * efficiency


def rates(
    state: Array, it: ArrayLike, ambient: ArrayLike, extracted: ArrayLike, plant: Plant
) -> Array:
    room, server = state[..., 0], state[..., 1]
    conductance = plant.conductance
    if plant.detailed:
        conductance *= 0.90 + 0.18 * np.clip(np.asarray(it) / 140, 0, 1.5)
    transfer = conductance * (server - room)
    return np.stack(
        (
            (transfer + plant.envelope * (ambient - room) - extracted) / plant.room_c,
            (it - transfer) / plant.server_c,
        ),
        axis=-1,
    )


def advance(
    state: ArrayLike,
    it: ArrayLike,
    ambient: ArrayLike,
    command: ArrayLike,
    plant: Plant = NOMINAL,
    efficiency: float | Array = 1,
    dt: float = DT,
) -> Array:
    """Explicit midpoint step under zero-order-held boundary conditions."""
    initial = np.asarray(state, dtype=float)
    extracted = cooling(command, ambient, efficiency, plant.detailed)
    middle = initial + 0.5 * dt * rates(initial, it, ambient, extracted, plant)
    return initial + dt * rates(middle, it, ambient, extracted, plant)


def electrical(command: ArrayLike, extracted: ArrayLike, ambient: ArrayLike) -> Array:
    cop = np.clip(4.6 - 0.055 * (np.asarray(ambient) - 18), 2.2, 5.6)
    return extracted / cop + 2.5 + 9 * (np.asarray(command) / CAPACITY) ** 3


def ramp(target: ArrayLike, previous: float | Array) -> Array:
    return np.clip(np.clip(target, previous - RAMP, previous + RAMP), 0, CAPACITY)
