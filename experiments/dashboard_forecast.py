"""Score the dashboard's fixed-command forecast against matching branches of the plant."""

import argparse
import json
from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient

from thermoai.api import app
from thermoai.control import controller
from thermoai.data import SPLITS, Episode, inputs, simulate
from thermoai.models import HORIZON, Twin
from thermoai.physics import PLANT, advance, rates


def score_origin(client: TestClient, episode: Episode, start: int) -> dict:
    signal = episode.inputs
    command = float(episode.command[start - 1])
    truth = episode.truth[start].copy()
    plan = []
    for i in range(start, start + HORIZON):
        it, outdoor = signal.it[i], signal.ambient[i]
        plan.append({"it_kw": float(it), "ambient_c": float(outdoor), "command_kw": command})
        # Hidden capacity and heat belong only to the reference branch.
        truth = advance(
            truth, it + signal.extra_heat[i], outdoor, command, PLANT, signal.efficiency[i]
        )

    response = client.post(
        "/api/forecast",
        json={
            "room_c": float(episode.observed[start, 0]),
            "server_c": float(episode.observed[start, 1]),
            "model": "hybrid",
            "plan": plan,
        },
    )
    response.raise_for_status()
    last = response.json()["path"][-1]
    # Positive room heat inflow at the endpoint is the instantaneous extraction
    # needed for zero room derivative, even if the damaged plant cannot deliver it.
    final = start + HORIZON - 1
    drift = rates(
        truth, signal.it[final] + signal.extra_heat[final], signal.ambient[final], 0, PLANT
    )
    needed = max(0.0, float(drift[0] * PLANT.room_c))
    return {
        "room_error_c": last["mean_c"][0] - float(truth[0]),
        "server_error_c": last["mean_c"][1] - float(truth[1]),
        "room_covered": bool(last["lower_c"][0] <= truth[0] <= last["upper_c"][0]),
        "demand_error_kw_th": last["room_hold_demand_kw_th"] - needed,
    }


def summarise(rows: list[dict]) -> dict:
    demand = np.array([row["demand_error_kw_th"] for row in rows])
    return {
        "windows": len(rows),
        "room_mae_c": float(np.mean([abs(r["room_error_c"]) for r in rows])),
        "server_mae_c": float(np.mean([abs(r["server_error_c"]) for r in rows])),
        "room_interval_coverage": float(np.mean([r["room_covered"] for r in rows])),
        "hold_demand_mae_kw_th": float(abs(demand).mean()),
        "hold_demand_bias_kw_th": float(demand.mean()),
    }


def evaluate() -> dict:
    twin = Twin.load()
    groups = {}
    with TestClient(app) as client:
        for scenario in ("normal", "failure"):
            results, per_seed = [], []
            for seed in SPLITS["test"]:
                signal = inputs(seed, fault=scenario)
                episode = simulate(signal, controller(twin, "hybrid"))
                rows = []
                # Sample the same time-of-day windows in both groups. The middle
                # third is continuously capacity-limited in the failure scenario.
                for start in range(
                    len(signal.it) // 3, 2 * len(signal.it) // 3 - HORIZON + 1, HORIZON
                ):
                    rows.append(score_origin(client, episode, start))
                per_seed.append({"seed": seed, **summarise(rows)})
                results.extend(rows)
            groups[scenario] = {"overall": summarise(results), "per_seed": per_seed}
    return {
        "horizon_min": 30,
        "origin_policy": "hybrid",
        "forecast_model": "hybrid",
        "groups": groups,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, default=Path("experiments/output/dashboard_forecast.json")
    )
    path = parser.parse_args().output
    result = evaluate()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    for name, group in result["groups"].items():
        print(name, group["overall"])
