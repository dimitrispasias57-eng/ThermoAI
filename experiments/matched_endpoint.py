"""Compare controller electricity after an identical, metered recovery period."""

import argparse
import json
from pathlib import Path

import numpy as np

from thermoai.control import controller
from thermoai.data import Episode, inputs, rule, simulate
from thermoai.metrics import operating
from thermoai.models import ASSETS, Twin
from thermoai.physics import (
    DT,
    PLANT,
    ROOM_MAX,
    ROOM_MIN,
    SERVER_MAX,
    Array,
    advance,
    cooling,
    electrical,
    ramp,
)

RECOVERY_STEPS = 72
RECOVERY_IT = 100.0
RECOVERY_ROOM = 24.0
STORAGE_TOLERANCE = 0.001  # kWh thermal, applied pairwise within each seed
STATE_TOLERANCE = 0.001  # degrees Celsius in each node
COMMAND_TOLERANCE = 0.001  # kW thermal
BOOTSTRAP_SEED = 20261210
BOOTSTRAP_DRAWS = 20000
CAPACITANCES = np.array([PLANT.room_c, PLANT.server_c])


def recovery_trajectory(state: Array, previous: float) -> tuple[Array, Array, Array]:
    """Meter a fixed six-hour tail. All policies hand off to the same ideal-sensor rule."""
    states = np.empty((RECOVERY_STEPS + 1, 2))
    commands = np.empty(RECOVERY_STEPS)
    power = np.empty(RECOVERY_STEPS)
    states[0] = state
    for i in range(RECOVERY_STEPS):
        target = rule(states[i], RECOVERY_IT, RECOVERY_ROOM, setpoint=RECOVERY_ROOM)
        commands[i] = previous = float(ramp(target, previous))
        removed = cooling(previous, RECOVERY_ROOM)
        power[i] = electrical(previous, removed, RECOVERY_ROOM)
        states[i + 1] = advance(states[i], RECOVERY_IT, RECOVERY_ROOM, previous, PLANT)
    return states, commands, power


def meter_episode(episode: Episode) -> dict:
    active = operating(episode)
    states, commands, power = recovery_trajectory(episode.truth[-1], episode.command[-1])
    recovery_kwh = float(power.sum() * DT / 3600)
    room, server = states[1:].T
    violations = (room > ROOM_MAX) | (room < ROOM_MIN) | (server > SERVER_MAX)
    return {
        "active_kwh": active["cooling_kwh"],
        "recovery_kwh": recovery_kwh,
        "total_kwh": active["cooling_kwh"] + recovery_kwh,
        "active_violation_min": active["violation_minutes"],
        "recovery_violation_min": float(violations.sum() * DT / 60),
        "terminal_c": states[-1].tolist(),
        "terminal_command_kw": float(commands[-1]),
        "terminal_storage_change_kwh_th": float(
            (states[-1] - episode.truth[0]) @ CAPACITANCES / 3600
        ),
    }


def check_endpoints(rows: list[dict]) -> dict:
    """Reject the entire comparison if a paired episode misses equilibrium or matching."""
    states = np.array([r["terminal_c"] for r in rows])
    effective_g = PLANT.conductance * (0.90 + 0.18 * RECOVERY_IT / 140)
    equilibrium = np.array([RECOVERY_ROOM, RECOVERY_ROOM + RECOVERY_IT / effective_g])
    absolute_error = float(np.max(abs(states - equilibrium)))
    state_spread = np.ptp(states, axis=0)
    storage_spread = float(np.ptp([r["terminal_storage_change_kwh_th"] for r in rows]))
    command_error = max(abs(r["terminal_command_kw"] - RECOVERY_IT) for r in rows)
    if not (
        absolute_error <= STATE_TOLERANCE
        and max(state_spread) <= STATE_TOLERANCE
        and storage_spread <= STORAGE_TOLERANCE
        and command_error <= COMMAND_TOLERANCE
    ):
        raise ValueError(
            f"Unmatched endpoint: {absolute_error=}, {state_spread=}, "
            f"{storage_spread=}, {command_error=}"
        )
    return {
        "max_node_error_c": absolute_error,
        "room_spread_c": float(state_spread[0]),
        "server_spread_c": float(state_spread[1]),
        "storage_spread_kwh_th": storage_spread,
        "command_error_kw": float(command_error),
    }


def paired_comparison(rows: list[dict], baseline: str, draws: np.ndarray) -> dict:
    # One sampling unit is a complete scenario with both policies and its metered tail.
    deltas = np.array(
        [s["policies"]["hybrid"]["total_kwh"] - s["policies"][baseline]["total_kwh"] for s in rows]
    )
    return {
        "hybrid_minus_baseline_mean_kwh": float(deltas.mean()),
        "paired_bootstrap_95pct_kwh": np.quantile(
            deltas[draws].mean(axis=1), [0.025, 0.975]
        ).tolist(),
        "hybrid_lower_count": int(sum(deltas < 0)),
        "hybrid_higher_count": int(sum(deltas > 0)),
    }


def experiment() -> dict:
    reference = json.loads((ASSETS / "benchmark.json").read_text())
    published = reference["control"]["normal"]
    seeds = [item["seed"] for item in published["hybrid"]["episodes"]]
    twin = Twin.load()

    def warm_rule(state, i, previous, signal):
        return rule(state, signal.it[i], signal.ambient[i], setpoint=25), False

    scenarios = []
    for index, seed in enumerate(seeds):
        signal = inputs(seed, n=reference["sample"]["steps_per_episode"])
        policies = {}
        for name in ("rule", "warm_rule", "physics", "hybrid"):
            policy = warm_rule if name == "warm_rule" else controller(twin, name)
            policies[name] = meter_episode(simulate(signal, policy))
            if name in published:
                release = published[name]["episodes"][index]
                if (
                    release["seed"] != seed
                    or abs(policies[name]["active_kwh"] - release["cooling_kwh"]) > 1e-8
                ):
                    raise ValueError(f"Release replay mismatch for {name}, seed {seed}")
        scenarios.append(
            {
                "seed": seed,
                "endpoint_check": check_endpoints(list(policies.values())),
                "policies": policies,
            }
        )

    means = {
        name: {
            metric: float(np.mean([s["policies"][name][metric] for s in scenarios]))
            for metric in (
                "active_kwh",
                "recovery_kwh",
                "total_kwh",
                "active_violation_min",
                "recovery_violation_min",
            )
        }
        for name in scenarios[0]["policies"]
    }
    if abs(means["warm_rule"]["active_kwh"] - reference["setpoint_ablation"]["cooling_kwh"]) > 1e-8:
        raise ValueError("Warm rule differs from the release ablation")

    rng = np.random.default_rng(BOOTSTRAP_SEED)
    draws = rng.integers(len(seeds), size=(BOOTSTRAP_DRAWS, len(seeds)))
    return {
        "protocol": {
            "active_steps": reference["sample"]["steps_per_episode"],
            "recovery_steps": RECOVERY_STEPS,
            "step_seconds": DT,
            "recovery_it_kw": RECOVERY_IT,
            "recovery_ambient_and_room_target_c": RECOVERY_ROOM,
            "state_tolerance_c": STATE_TOLERANCE,
            "storage_tolerance_kwh_th": STORAGE_TOLERANCE,
            "command_tolerance_kw": COMMAND_TOLERANCE,
            "bootstrap_seed": BOOTSTRAP_SEED,
            "bootstrap_draws": BOOTSTRAP_DRAWS,
        },
        "means": means,
        "paired_comparisons": {
            name: paired_comparison(scenarios, name, draws)
            for name in ("rule", "warm_rule", "physics")
        },
        "scenarios": scenarios,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, default=Path("experiments/output/matched_endpoint.json")
    )
    args = parser.parse_args()
    report = experiment()
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(f"{len(report['scenarios'])} paired scenarios verified. Results written to {args.output}")
