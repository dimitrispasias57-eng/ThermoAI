"""Run from the repository root with uv run python experiments/run.py."""

import argparse
import csv
import json
import platform
from dataclasses import replace
from pathlib import Path
from time import perf_counter

import numpy as np

from thermoai.control import controller
from thermoai.data import FAULTS, SPLITS, Episode, inputs, rule, simulate
from thermoai.diagnostics import detect, fit_detector
from thermoai.metrics import operating
from thermoai.models import ASSETS, MODELS, Twin, calibrate, features, fit, rollout_errors
from thermoai.physics import PLANT


def group(split: str, scenario: str = "normal") -> list[Episode]:
    return [simulate(inputs(seed, fault=scenario), excite=True) for seed in SPLITS[split]]


def error_summary(errors: np.ndarray, radii: np.ndarray | None) -> dict:
    result = {}
    for h in (0, 2, 5):
        e = errors[:, h]
        item = {
            "mae_c": abs(e).mean(axis=0).tolist(),
            "rmse_c": np.sqrt((e**2).mean(axis=0)).tolist(),
            "max_abs_c": abs(e).max(axis=0).tolist(),
        }
        if radii is not None:
            item["coverage"] = (abs(e) <= radii[h]).mean(axis=0).tolist()
        result[str(5 * (h + 1))] = item
    return result


def anomaly_metrics(episodes: list[Episode], twin: Twin) -> dict:
    flags = [detect(e, twin) for e in episodes]
    report = {}
    for method in ("statistical", "learned"):
        y = np.concatenate([e.inputs.active for e in episodes])
        pred = np.concatenate([f[method] for f in flags])
        delays = []
        for e, f in zip(episodes, flags, strict=True):
            labels = e.inputs.active
            detected = np.flatnonzero(labels & f[method])
            if len(detected):
                delays.append(int(detected[0] - np.flatnonzero(labels)[0] + 1) * 5)
        report[method] = {
            "recall": float(pred[y].mean()) if y.any() else None,
            "accuracy": float((pred == y).mean()),
            "false_alarm_rate": float(pred[~y].mean()),
            "detected_events": len(delays),
            "events": sum(bool(e.inputs.active.any()) for e in episodes),
            "median_delay_minutes": float(np.median(delays)) if delays else None,
        }
    return report


def benchmark() -> tuple[dict, dict]:
    train, val, test = [group(split) for split in SPLITS]
    twin = Twin(fit(train))
    calibrate(twin, val)
    faults = [
        simulate(inputs(seed, fault=FAULTS[seed % len(FAULTS)]), excite=True)
        for seed in SPLITS["train"]
    ]
    fit_detector(twin, train, faults, val)
    stress = [simulate(inputs(seed, offset=13, load=1.22), excite=True) for seed in SPLITS["test"]]
    report = {
        "sample": {
            "train": len(train),
            "validation": len(val),
            "test": len(test),
            "steps_per_episode": len(test[0].command),
        },
        "runtime": {"python": platform.python_version(), "platform": platform.platform()},
        "forecast": {},
        "control": {},
        "detection": {},
        "sensitivity": {},
    }
    x = features(
        test[0].observed[:1], test[0].inputs.it[:1], test[0].inputs.ambient[:1], test[0].command[:1]
    )
    for name in (*MODELS, "extended_ridge"):
        radii = np.array(twin.bundle["radius"][name]) if name in MODELS else None
        twin.step(x, name)
        timer = perf_counter()
        for _ in range(500):
            twin.step(x, name)
        latency = (perf_counter() - timer) * 2e3
        report["forecast"][name] = {
            "test": error_summary(rollout_errors(twin, test, name), radii),
            "hot_high_load": error_summary(rollout_errors(twin, stress, name), radii),
            "inference_us": latency,
        }
    for fault in ("normal", *FAULTS):
        report["detection"][fault] = anomaly_metrics(group("test", fault), twin)
    for condition in ("normal", "degradation", "failure", "heatwave"):
        report["control"][condition] = {}
        for strategy in ("rule", "physics", "hybrid"):
            rows = []
            for seed in SPLITS["test"]:
                signal = inputs(seed, fault=condition)
                timer = perf_counter()
                e = simulate(signal, controller(twin, strategy))
                metrics = operating(e)
                metrics["replay_ms_per_step"] = (perf_counter() - timer) * 1000 / len(e.command)
                rows.append(dict(seed=seed, **metrics))
            report["control"][condition][strategy] = {
                "episodes": rows,
                "mean": {k: float(np.mean([row[k] for row in rows])) for k in metrics},
            }

    # Separate the temperature target choice from the benefit of predictive control.
    def warm_rule(state, i, previous, signal):
        return rule(state, signal.it[i], signal.ambient[i], setpoint=25), False

    warm = [operating(simulate(inputs(seed), warm_rule)) for seed in SPLITS["test"]]
    report["setpoint_ablation"] = {k: float(np.mean([row[k] for row in warm])) for k in warm[0]}
    for field in ("room_c", "server_c", "conductance", "envelope"):
        for factor in (0.8, 1.2):
            plant = replace(PLANT, **{field: getattr(PLANT, field) * factor})
            varied = [simulate(inputs(seed), excite=True, plant=plant) for seed in SPLITS["test"]]
            errors = rollout_errors(twin, varied, "hybrid")
            report["sensitivity"][f"{field}_{factor}"] = abs(errors[:, -1]).mean(axis=0).tolist()
    return twin.bundle, report


def export(path: Path, seed: int, fault: str):
    e = simulate(inputs(seed, fault=fault), excite=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "date",
                "minute_start",
                "it_kw",
                "ambient_c",
                "command_kw_th",
                "delivered_kw_th",
                "electric_kw",
                "room_c_held",
                "server_c_held",
                "room_missing",
                "server_missing",
                "next_room_true_c",
                "next_server_true_c",
                "active_fault",
            ]
        )
        for i in range(len(e.command)):
            writer.writerow(
                [
                    e.inputs.day,
                    i * 5,
                    e.inputs.it[i],
                    e.inputs.ambient[i],
                    e.command[i],
                    e.demand[i],
                    e.power[i],
                    *e.observed[i],
                    *e.inputs.missing[i],
                    *e.truth[i + 1],
                    fault if e.inputs.active[i] else "normal",
                ]
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", type=Path)
    parser.add_argument("--output", type=Path, default=ASSETS)
    parser.add_argument("--seed", type=int, default=57)
    parser.add_argument("--scenario", choices=("normal", *FAULTS), default="normal")
    args = parser.parse_args()
    if args.export:
        export(args.export, args.seed, args.scenario)
    else:
        bundle, report = benchmark()
        args.output.mkdir(parents=True, exist_ok=True)
        for name, value in (("models", bundle), ("benchmark", report)):
            (args.output / f"{name}.json").write_text(
                json.dumps(value, indent=2, allow_nan=False) + "\n"
            )
        print(f"Saved trained weights and held-out evidence to {args.output}")
