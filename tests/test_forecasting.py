from copy import deepcopy

import numpy as np
import pytest

from thermoai.data import inputs, simulate
from thermoai.models import MODELS, Twin, calibrate, features, fit, rollout_errors


def test_retraining_and_held_out_calibration():
    train = [simulate(inputs(i), excite=True) for i in range(20)]
    val = [simulate(inputs(50, 60), excite=True)]
    twin = Twin(fit(train))
    weights = deepcopy(twin.bundle["hybrid"])
    calibrate(twin, val)
    assert weights == twin.bundle["hybrid"]
    for name in MODELS:
        err = rollout_errors(twin, val, name)
        assert err.shape == (55, 6, 2)
        radii = np.array(twin.bundle["radius"][name])
        assert ((abs(err) <= radii).mean(axis=0) >= 0.9).all()


@pytest.mark.parametrize("name", (*MODELS, "extended_ridge"))
def test_batch_and_single_forecasts_agree(name):
    twin = Twin.load()
    e = simulate(inputs(60, 30))
    x = features(e.observed[:-1], e.inputs.it, e.inputs.ambient, e.command)
    result = twin.step(x, name)
    assert np.allclose(result, np.vstack([twin.step(row[None, :], name) for row in x]))
    if name == "persistence":
        assert np.array_equal(result, e.observed[:-1])
