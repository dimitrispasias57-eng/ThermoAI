"""Numeric inference artifacts trained on observed transitions. No pickle loading."""

import json
from pathlib import Path
from typing import Any

import numpy as np

from .data import Episode
from .physics import Array, advance

MODELS = ("persistence", "physics", "ridge", "neural", "hybrid")
HORIZON = 6
ASSETS = Path(__file__).parent / "artifacts"
Bundle = dict[str, Any]


def features(state: Array, it: Array, ambient: Array, command: Array) -> Array:
    return np.stack(
        np.broadcast_arrays(state[..., 0], state[..., 1], it, ambient, command), axis=-1
    )


def design(x: Array, extended: bool) -> Array:
    if not extended:
        return x
    room, server, it, ambient, command = x.T
    return np.column_stack(
        (x, (server - room) * it / 100, command * np.maximum(ambient - 25, 0) / 100)
    )


def physics(x: Array) -> Array:
    return advance(x[:, :2], x[:, 2], x[:, 3], x[:, 4])


def fit(episodes: list[Episode]) -> Bundle:
    from sklearn.linear_model import Ridge
    from sklearn.neural_network import MLPRegressor
    from threadpoolctl import threadpool_limits

    x = np.concatenate(
        [features(e.observed[:-1], e.inputs.it, e.inputs.ambient, e.command) for e in episodes]
    )
    y = np.concatenate([e.observed[1:] for e in episodes])
    valid = np.concatenate(
        [~(e.inputs.missing[:-1] | e.inputs.missing[1:]).any(axis=1) for e in episodes]
    )
    x, y = x[valid], y[valid]
    bundle: Bundle = {"version": 1, "domain": [x.min(axis=0).tolist(), x.max(axis=0).tolist()]}
    for name in ("ridge", "neural", "hybrid", "extended_ridge"):
        matrix = design(x, name in ("hybrid", "extended_ridge"))
        mean, scale = matrix.mean(axis=0), matrix.std(axis=0).clip(1e-8)
        z = (matrix - mean) / scale
        target = y - (physics(x) if name == "hybrid" else x[:, :2])
        weights = {"mean": mean.tolist(), "scale": scale.tolist()}
        if name == "neural":
            model = MLPRegressor(
                hidden_layer_sizes=(16,),
                activation="tanh",
                solver="lbfgs",
                max_iter=2200,
                tol=5e-5,
                random_state=17,
            )
            with threadpool_limits(1):
                model.fit(z, target)
            weights.update(
                w=[a.tolist() for a in model.coefs_], b=[a.tolist() for a in model.intercepts_]
            )
        else:
            reg = Ridge(alpha=2).fit(z, target)
            weights.update(w=reg.coef_.T.tolist(), b=reg.intercept_.tolist())
        bundle[name] = weights
    return bundle


class Twin:
    def __init__(self, bundle: Bundle):
        self.bundle = bundle
        self.weights = {}
        for name in ("ridge", "neural", "hybrid", "extended_ridge"):
            self.weights[name] = {
                k: (
                    [np.array(a) for a in v]
                    if name == "neural" and k in ("w", "b")
                    else np.array(v)
                )
                for k, v in bundle[name].items()
            }

    def step(self, x: Array, name: str) -> Array:
        if name == "persistence":
            return x[:, :2].copy()
        if name == "physics":
            return physics(x)
        p = self.weights[name]
        z = (design(x, name in ("hybrid", "extended_ridge")) - p["mean"]) / p["scale"]
        if name == "neural":
            hidden = np.tanh(z @ p["w"][0] + p["b"][0])
            return x[:, :2] + hidden @ p["w"][1] + p["b"][1]
        base = physics(x) if name == "hybrid" else x[:, :2]
        return base + z @ p["w"] + p["b"]

    @classmethod
    def load(cls) -> "Twin":
        return cls(json.loads((ASSETS / "models.json").read_text()))


def rollout_errors(twin: Twin, episodes: list[Episode], name: str) -> Array:
    """All valid origins within each episode; each rollout runs open-loop."""
    errors = []
    for e in episodes:
        n = len(e.command) - HORIZON + 1
        state = e.observed[:n]
        path = []
        for h in range(HORIZON):
            j = slice(h, h + n)
            state = twin.step(
                features(state, e.inputs.it[j], e.inputs.ambient[j], e.command[j]), name
            )
            path.append(state - e.truth[h + 1 : h + 1 + n])
        errors.append(np.stack(path, axis=1))
    return np.concatenate(errors)


def calibrate(twin: Twin, validation: list[Episode]) -> None:
    twin.bundle["radius"] = {
        name: np.quantile(
            abs(rollout_errors(twin, validation, name)), 0.9, axis=0, method="higher"
        ).tolist()
        for name in MODELS
    }
