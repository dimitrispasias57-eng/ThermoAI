import numpy as np
import pytest

from thermoai.control import controller
from thermoai.data import inputs, rule, simulate
from thermoai.diagnostics import detect, fit_detector
from thermoai.metrics import operating
from thermoai.models import Twin


@pytest.mark.parametrize("strategy", ("rule", "physics", "hybrid"))
def test_ramp_and_energy_accounting_during_failure(strategy):
    twin = Twin.load()
    signal = inputs(59, fault="failure")
    e = simulate(signal, controller(twin, strategy))
    assert np.all((0 <= e.command) & (e.command <= 185))
    assert np.max(abs(np.diff(e.command))) <= 18 + 1e-10
    m = operating(e)
    assert m["pue_proxy"] == pytest.approx((sum(signal.it) + sum(e.power)) / sum(signal.it))
    assert m["cooling_kwh"] == pytest.approx(sum(e.power) / 12)
    assert m["violation_minutes"] > 0


def test_missing_or_unseen_inputs_trigger_conventional_fallback():
    twin = Twin.load()
    sig = inputs(58, offset=50)
    state = np.array([23, 36])
    target, fallback = controller(twin, "hybrid")(state, 2, 100, sig)
    assert fallback and target == rule(state, sig.it[2], sig.ambient[2])


def test_fault_detector_causality_and_detection_delay():
    twin = Twin.load()
    normal = [simulate(inputs(4))]
    faults = [simulate(inputs(4, fault="failure"))]
    fit_detector(twin, normal, faults, [simulate(inputs(44))])
    reference = detect(normal[0], twin)
    fault = detect(faults[0], twin)
    onset = int(np.flatnonzero(faults[0].inputs.active)[0])
    assert fault["learned"][:onset] == reference["learned"][:onset]
    assert any(fault["learned"][onset : onset + 6])
    assert all(a["minute"] % 5 == 0 for a in fault["alerts"])
