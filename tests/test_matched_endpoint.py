import json
from pathlib import Path

import numpy as np
import pytest

from experiments.matched_endpoint import check_endpoints, experiment, recovery_trajectory
from experiments.verify_release import compare


def test_equilibrium_recovery_charges_all_six_hours():
    # Independent steady-state balance at 100 kW IT and equal room/outdoor temperatures.
    server = 24 + 100 / (8.3 * (0.90 + 0.18 * 100 / 140))
    states, commands, power = recovery_trajectory(np.array([24, server]), 100)
    np.testing.assert_allclose(states[:, 0], 24, atol=1e-10)
    np.testing.assert_allclose(states[:, 1], server, atol=1e-10)
    np.testing.assert_allclose(commands, 100, atol=1e-10)
    draw = 100 / (4.6 - 0.055 * 6) + 2.5 + 9 * (100 / 185) ** 3
    assert power.sum() / 12 == pytest.approx(6 * draw)


def test_recovery_continues_the_actual_state_and_actuator():
    start = np.array([26.5, 42])
    states, commands, _ = recovery_trajectory(start, 0)
    np.testing.assert_array_equal(states[0], start)
    assert commands[0] == 18
    assert np.max(abs(np.diff(commands))) <= 18 + 1e-10
    assert np.all((0 <= commands) & (commands <= 185))


def test_equal_total_storage_cannot_mask_unmatched_node_temperatures():
    server = 24 + 100 / (8.3 * (0.90 + 0.18 * 100 / 140))
    row = {
        "terminal_storage_change_kwh_th": 0,
        "terminal_command_kw": 100,
        "terminal_c": [24, server],
    }
    other = dict(row, terminal_c=[24.1, server - 0.1 * 11100 / 4800])
    with pytest.raises(ValueError, match="Unmatched endpoint"):
        check_endpoints([row, other])


def test_published_paired_results_reproduce():
    artifact = Path(__file__).resolve().parents[1] / "benchmarks" / "matched_endpoint.json"
    compare(json.loads(artifact.read_text()), experiment())
