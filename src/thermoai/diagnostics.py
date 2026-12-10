"""Causal innovation diagnostics calibrated without access to test fault labels."""

import numpy as np
from sklearn.linear_model import LogisticRegression

from .data import Episode
from .models import Bundle, Twin, features
from .physics import ROOM_MAX, Array


def indicators(e: Episode, twin: Twin) -> Array:
    x = features(e.observed[:-1], e.inputs.it, e.inputs.ambient, e.command)
    innovation = e.observed[1:] - twin.step(x, "hybrid")
    smooth = np.zeros(2)
    rows = []
    for i, err in enumerate(innovation):
        smooth = 0.78 * smooth + 0.22 * err
        rows.append([*abs(err), *abs(smooth), max(e.observed[i+1, 0] - ROOM_MAX, 0),
                     abs(err[0] - err[1])])
    return np.array(rows)


def scores(matrix: Array, params: Bundle) -> tuple[Array, Array]:
    z = (matrix - params["mean"]) / params["scale"]
    return np.max(z[:, :4], axis=1), z @ params["weights"] + params["intercept"]


def fit_detector(twin: Twin, normal: list[Episode], faults: list[Episode],
                 validation: list[Episode]) -> None:
    episodes = normal + faults
    x = np.concatenate([indicators(e, twin) for e in episodes])
    labels = np.concatenate([e.inputs.active for e in episodes])
    mean, scale = x.mean(axis=0), x.std(axis=0).clip(1e-6)
    reg = LogisticRegression(class_weight="balanced", max_iter=300).fit((x-mean)/scale, labels)
    params = {"mean": mean.tolist(), "scale": scale.tolist(), "weights": reg.coef_[0].tolist(),
              "intercept": float(reg.intercept_[0])}
    val = np.concatenate([indicators(e, twin) for e in validation])
    params["thresholds"] = [float(np.quantile(s, 0.99)) for s in scores(val, params)]
    twin.bundle["detector"] = params


def detect(e: Episode, twin: Twin) -> dict:
    matrix = indicators(e, twin)
    params = twin.bundle["detector"]
    stat, learned = scores(matrix, params)
    alerts = []
    for i in np.flatnonzero(learned > params["thresholds"][1]):
        dominant = np.argmax(((matrix[i]-params["mean"])/params["scale"])[:5])
        alerts.append({"minute": int(i+1)*5, "reason": ["room prediction residual",
                       "server prediction residual", "persistent room drift", "persistent server drift",
                       "room limit exceeded"][dominant]})
    return {"statistical": (stat > params["thresholds"][0]).tolist(),
            "learned": (learned > params["thresholds"][1]).tolist(), "alerts": alerts}

