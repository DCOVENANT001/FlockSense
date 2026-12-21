"""Gompertz model: the fitting code recovers known parameters from noiseless data."""

import numpy as np
import pytest

from flocksense.growth import (
    GrowthFitError,
    anchored_b,
    fit_gompertz_anchored,
    fit_gompertz_free,
    gompertz,
)

TRUE_A, TRUE_W0, TRUE_K = 5.0, 0.045, 0.045
TRUE_B = float(np.log(TRUE_A / TRUE_W0))
BOUNDS = ((1.0, 0.005), (15.0, 0.15))


def test_curve_basic_properties():
    t = np.arange(0, 60)
    w = gompertz(t, TRUE_A, TRUE_B, TRUE_K)
    assert w[0] == pytest.approx(TRUE_W0)  # W(0) = A·e^(−b)
    assert np.all(np.diff(w) > 0)
    assert w[-1] < TRUE_A  # approaches A from below


def test_free_fit_recovers_parameters_on_noiseless_data():
    t = np.arange(0, 57, 7)
    params = fit_gompertz_free(t, gompertz(t, TRUE_A, TRUE_B, TRUE_K))
    assert params.A == pytest.approx(TRUE_A, rel=1e-3)
    assert params.b == pytest.approx(TRUE_B, rel=1e-3)
    assert params.k == pytest.approx(TRUE_K, rel=1e-3)


@pytest.mark.parametrize("weeks", [[1, 2, 3], [1, 2, 3, 4], [2, 3, 4, 5, 6]])
def test_anchored_fit_recovers_parameters_from_few_points(weeks):
    t = np.array(weeks) * 7.0
    # Small, deterministic perturbation so the covariance is finite (a perfect fit
    # gives zero residual variance), while staying effectively noiseless.
    w = gompertz(t, TRUE_A, TRUE_B, TRUE_K) * (1 + 1e-6 * np.cos(t))
    fit = fit_gompertz_anchored(t, w, w0=TRUE_W0, p0=(4.0, 0.03), bounds=BOUNDS)
    assert fit.A == pytest.approx(TRUE_A, rel=1e-3)
    assert fit.k == pytest.approx(TRUE_K, rel=1e-3)
    assert fit.params.b == pytest.approx(float(anchored_b(TRUE_A, TRUE_W0)), rel=1e-3)
    assert fit.weight(42) == pytest.approx(gompertz(42, TRUE_A, TRUE_B, TRUE_K), rel=1e-3)


def test_anchored_fit_needs_three_points():
    with pytest.raises(GrowthFitError, match="at least 3"):
        fit_gompertz_anchored([7, 14], [0.2, 0.5], w0=0.04, p0=(4, 0.03), bounds=BOUNDS)


def test_non_convergence_raises_growth_fit_error():
    # Weights that fall with age cannot be fitted by a growth curve within bounds
    # in one iteration.
    with pytest.raises(GrowthFitError):
        fit_gompertz_anchored(
            [7, 14, 21], [0.9, 0.5, 0.2], w0=0.04, p0=(4, 0.03), bounds=BOUNDS, max_iterations=1
        )
