"""Causal innovation diagnostics calibrated without access to test fault labels."""

import numpy as np

from .data import Episode
from .models import Bundle, Twin, features
from .physics import ROOM_MAX, Array


def innovation_features(error: Array, previous_smooth: Array, room: float) -> tuple[Array, Array]:
    smooth = 0.78 * previous_smooth + 0.22 * error
    row = np.array([*abs(error), *abs(smooth), max(room - ROOM_MAX, 0), abs(error[0] - error[1])])
    return row, smooth


def indicators(e: Episode, twin: Twin) -> Array:
    x = features(e.observed[:-1], e.inputs.it, e.inputs.ambient, e.command)
    innovation = e.observed[1:] - twin.step(x, "hybrid")
    smooth = np.zeros(2)
    rows = []
    for i, err in enumerate(innovation):
        row, smooth = innovation_features(err, smooth, e.observed[i + 1, 0])
        rows.append(row)
    return np.array(rows)


def scores(matrix: Array, params: Bundle) -> tuple[Array, Array]:
    z = (matrix - params["mean"]) / params["scale"]
    return np.max(z[:, :4], axis=1), z @ params["weights"] + params["intercept"]


def fit_detector(
    twin: Twin, normal: list[Episode], faults: list[Episode], validation: list[Episode]
) -> None:
    from sklearn.linear_model import LogisticRegression

    episodes = normal + faults
    x = np.concatenate([indicators(e, twin) for e in episodes])
    labels = np.concatenate([e.inputs.active for e in episodes])
    mean, scale = x.mean(axis=0), x.std(axis=0).clip(1e-6)
    reg = LogisticRegression(class_weight="balanced", max_iter=300).fit((x - mean) / scale, labels)
    params = {
        "mean": mean.tolist(),
        "scale": scale.tolist(),
        "weights": reg.coef_[0].tolist(),
        "intercept": float(reg.intercept_[0]),
    }
    val = np.concatenate([indicators(e, twin) for e in validation])
    params["thresholds"] = [float(np.quantile(s, 0.99)) for s in scores(val, params)]
    twin.bundle["detector"] = params


def detect(e: Episode, twin: Twin) -> dict:
    matrix = indicators(e, twin)
    params = twin.bundle["detector"]
    stat, learned = scores(matrix, params)
    alerts = []
    for i in np.flatnonzero(learned > params["thresholds"][1]):
        dominant = np.argmax(((matrix[i] - params["mean"]) / params["scale"])[:5])
        alerts.append(
            {
                "minute": int(i + 1) * 5,
                "reason": [
                    "room prediction residual",
                    "server prediction residual",
                    "persistent room drift",
                    "persistent server drift",
                    "room limit exceeded",
                ][dominant],
            }
        )
    return {
        "statistical": (stat > params["thresholds"][0]).tolist(),
        "learned": (learned > params["thresholds"][1]).tolist(),
        "alerts": alerts,
    }
