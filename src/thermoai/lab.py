"""Shared validated requests and scientific operations for HTTP and browser runtimes."""

from functools import lru_cache
from typing import Annotated, Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field

from .control import controller
from .data import inputs, simulate
from .diagnostics import detect
from .metrics import operating
from .models import Twin, features
from .physics import NOMINAL
from .responses import Alert, OperatingMetrics, Point

Strategy = Literal["rule", "physics", "hybrid"]
Model = Literal["persistence", "physics", "ridge", "neural", "hybrid"]


class Schema(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Scenario(Schema):
    seed: int = Field(default=57, ge=0, le=19999)
    scenario: Literal[
        "normal", "degradation", "heat_surge", "sensor_bias", "failure", "heatwave"
    ] = "normal"
    steps: int = Field(default=144, ge=24, le=288)
    load: float = Field(default=1, ge=0.65, le=1.45)
    ambient_offset: float = Field(default=0, ge=-10, le=15)
    strategy: Strategy = "hybrid"


class Boundary(Schema):
    it_kw: float = Field(ge=0, le=300)
    ambient_c: float = Field(ge=-30, le=70)
    command_kw: float = Field(ge=0, le=185)


class SimulationResult(Schema):
    date: str
    scenario: Scenario
    summary: OperatingMetrics
    points: list[Point]
    alerts: list[Alert]


class Forecast(Schema):
    room_c: float = Field(ge=-100, le=200)
    server_c: float = Field(ge=-100, le=260)
    model: Model = "hybrid"
    plan: Annotated[list[Boundary], Field(min_length=1, max_length=6)]


@lru_cache(maxsize=1)
def model() -> Twin:
    return Twin.load()


def replay(s: Scenario, strategy: Strategy | None = None):
    signal = inputs(s.seed, s.steps, s.scenario, s.load, s.ambient_offset)
    return simulate(signal, controller(model(), strategy or s.strategy))


def simulation(s: Scenario):
    e = replay(s)
    diag = detect(e, model())
    points = [
        {
            "minute": (i + 1) * 5,
            "room_c": float(e.observed[i + 1, 0]),
            "server_c": float(e.observed[i + 1, 1]),
            "ambient_c": float(e.inputs.ambient[i]),
            "it_kw": float(e.inputs.it[i]),
            "command_kw": float(e.command[i]),
            "cooling_kw": float(e.demand[i]),
            "electric_kw": float(e.power[i]),
            "missing": e.inputs.missing[i + 1].tolist(),
            "fallback": bool(e.fallback[i]),
            "alert": diag["learned"][i],
            "event_active": bool(e.inputs.active[i]),
        }
        for i in range(len(e.command))
    ]
    return {
        "date": str(e.inputs.day),
        "scenario": s.model_dump(),
        "summary": operating(e),
        "points": points,
        "alerts": diag["alerts"],
    }


def forecast(f: Forecast):
    twin = model()
    state = np.array([[f.room_c, f.server_c]])
    radius = np.array(twin.bundle["radius"][f.model])
    low, high = np.array(twin.bundle["domain"])
    path = []
    outside = False
    for i, boundary in enumerate(f.plan):
        x = features(state, boundary.it_kw, boundary.ambient_c, boundary.command_kw)
        outside |= bool(np.any(x < low) or np.any(x > high))
        state = twin.step(x, f.model)
        room, server = state[0]
        holding_load = NOMINAL.conductance * (server - room) + NOMINAL.envelope * (
            boundary.ambient_c - room
        )
        path.append(
            {
                "ahead_min": (i + 1) * 5,
                "room_hold_demand_kw_th": float(max(0, holding_load)),
                "mean_c": state[0].tolist(),
                "lower_c": (state[0] - radius[i]).tolist(),
                "upper_c": (state[0] + radius[i]).tolist(),
            }
        )
    return {
        "model": f.model,
        "outside_training_range": outside,
        "nominal_coverage": 0.9,
        "path": path,
    }


def optimise(s: Scenario):
    return {strategy: operating(replay(s, strategy)) for strategy in ("rule", "physics", "hybrid")}


def anomalies(s: Scenario):
    return detect(replay(s), model())
