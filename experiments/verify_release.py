"""Compare an independent regeneration against the reference, excluding machine timings."""

import argparse
import json
from pathlib import Path

import numpy as np

from thermoai.models import ASSETS


def compare(left, right, path="root"):
    if isinstance(left, dict):
        assert left.keys() == right.keys(), path
        for key in left:
            if key not in {"runtime", "inference_us", "replay_ms_per_step"}:
                compare(left[key], right[key], path + "." + key)
    elif isinstance(left, list):
        assert len(left) == len(right), path
        for i, (a, b) in enumerate(zip(left, right, strict=True)):
            compare(a, b, f"{path}[{i}]")
    elif isinstance(left, (float, int)):
        np.testing.assert_allclose(left, right, rtol=1e-8, atol=1e-9, err_msg=path)
    else:
        assert left == right, path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("regenerated", type=Path)
    folder = parser.parse_args().regenerated
    for name in ("models.json", "benchmark.json"):
        compare(json.loads((ASSETS / name).read_text()), json.loads((folder / name).read_text()))
    print("Release weights and scientific results reproduced within numerical tolerance.")
