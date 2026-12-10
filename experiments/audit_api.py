"""Independently audit the deployed HTTP surface using only the standard library."""

import argparse
import json
from itertools import pairwise
from math import isclose, isfinite
from urllib.request import Request, urlopen


def post(url: str, endpoint: str, payload: dict) -> dict:
    request = Request(
        url + "/api/" + endpoint,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def audit(url: str) -> None:
    for name in ("normal", "degradation", "failure", "heat_surge", "sensor_bias", "heatwave"):
        scenario = {"seed": 1801, "scenario": name, "load": 1.45, "ambient_offset": 15, "steps": 96}
        comparison = post(url, "optimisation", scenario)
        reference = None
        for strategy in ("rule", "physics", "hybrid"):
            run = post(url, "simulation", dict(scenario, strategy=strategy))
            rows = run["points"]
            assert len(rows) == 96
            boundary = [(p["it_kw"], p["ambient_c"]) for p in rows]
            if reference is not None:
                assert reference == boundary
            reference = boundary
            assert [p["minute"] for p in rows] == list(range(5, 481, 5))
            assert all(isfinite(p["room_c"]) and isfinite(p["server_c"]) for p in rows)
            assert all(0 <= p["command_kw"] <= 185 for p in rows)
            assert all(
                abs(a["command_kw"] - b["command_kw"]) <= 18 + 1e-8 for a, b in pairwise(rows)
            )
            heat = sum(p["cooling_kw"] for p in rows) / 12
            power = sum(p["electric_kw"] for p in rows) / 12
            it = sum(p["it_kw"] for p in rows) / 12
            for key, expected in (
                ("cooling_kwh", power),
                ("delivered_kwh_th", heat),
                ("it_kwh", it),
                ("pue_proxy", (it + power) / it),
            ):
                assert isclose(comparison[strategy][key], expected, rel_tol=1e-10), (
                    name,
                    strategy,
                    key,
                )
            assert comparison[strategy] == run["summary"]
    print(
        "Black-box audit passed 18 stressed replays, paired boundaries, ramp limits and energy totals."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", nargs="?", default="http://127.0.0.1:8000")
    audit(parser.parse_args().url.rstrip("/"))
