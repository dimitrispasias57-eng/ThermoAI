import numpy as np
import pytest
from scipy.integrate import solve_ivp

from thermoai.data import FAULTS, SPLITS, inputs, simulate
from thermoai.physics import DT, PLANT, advance, cooling, rates


def test_energy_balance_matches_integrated_boundary_flux():
    state = np.array([24.0, 36.0])
    q = cooling(103, 33)
    middle = state + DT / 2 * rates(state, 110, 33, q, PLANT)
    end = advance(state, 110, 33, 103, PLANT)
    stored = (end - state) @ [PLANT.room_c, PLANT.server_c]
    assert stored == pytest.approx(DT * (110 + PLANT.envelope * (33 - middle[0]) - q), abs=1e-8)


def test_second_order_convergence_against_independent_solver():
    # Independently assemble both thermal balances for constant forcing.
    g = 8.3 * (0.90 + 0.18 * 105 / 140)

    def ode(t, s):
        flux = g * (s[1] - s[0])
        return [(flux + 1.1 * (31 - s[0]) - 110 * (1 - 0.006 * 6)) / 11100, (105 - flux) / 4800]

    start = [23, 40]
    ref = solve_ivp(ode, (0, 600), start, rtol=1e-12, atol=1e-12).y[:, -1]
    errors = []
    for steps in (4, 8, 16):
        state = start
        for _ in range(steps):
            state = advance(state, 105, 31, 110, PLANT, dt=600 / steps)
        errors.append(np.linalg.norm(state - ref))
    assert min(np.array(errors[:-1]) / errors[1:]) > 3.8


@pytest.mark.parametrize("fault", ("normal", *FAULTS))
def test_paired_episodes_and_missing_telemetry(fault):
    signal = inputs(8, fault=fault)
    e = simulate(signal)
    assert np.isfinite(e.truth).all()
    assert np.array_equal(e.truth, simulate(inputs(8, fault=fault)).truth)
    assert np.array_equal(signal.it, inputs(8).it)
    assert np.all(e.observed[1:][signal.missing[1:]] == e.observed[:-1][signal.missing[1:]])
    assert np.max(abs(np.diff(e.command))) <= 18 + 1e-10
    assert (e.power > 0).all()


def test_episode_dates_are_disjoint():
    dates = [[inputs(i).day for i in indices] for indices in SPLITS.values()]
    assert max(dates[0]) < min(dates[1]) <= max(dates[1]) < min(dates[2])
