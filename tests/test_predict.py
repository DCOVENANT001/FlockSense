"""Prediction methods, their intervals and every fallback path."""

import numpy as np
import pytest

from flocksense.growth import GrowthFitError, gompertz_anchored
from flocksense.predict import (
    Method,
    ResidualCalibration,
    available_methods,
    predict_sale_weight,
)
from flocksense.predict import gompertz as gompertz_module
from flocksense.standards import get_standard

STANDARD = get_standard("ross_308")
WEEK_AGES = np.arange(1, 7) * 7


def _standard_weights(scale: float, weeks: int = 6) -> list[float]:
    return list(scale * STANDARD.weight_at(WEEK_AGES[:weeks]))


# --------------------------------------------------------------------------- #
# Method 1: curve scaling
# --------------------------------------------------------------------------- #


def test_curve_scaling_recovers_a_constant_ratio(flock_factory):
    flock = flock_factory(_standard_weights(0.95))
    prediction = predict_sale_weight(flock, cutoff_week=3, method=Method.CURVE_SCALING)
    assert prediction.point_kg == pytest.approx(0.95 * STANDARD.weight_at(42))
    assert prediction.n_points_used == 3
    assert not prediction.used_fallback


def test_curve_scaling_weights_recent_weeks_more(flock_factory):
    weights = _standard_weights(1.0, weeks=3)
    weights[0] *= 0.80  # an early weighing far below standard
    prediction = predict_sale_weight(flock_factory(weights), 3, Method.CURVE_SCALING)
    ratio = prediction.point_kg / float(STANDARD.weight_at(42))
    assert 0.95 < ratio < 1.0  # pulled down a little, not to the plain mean (0.933)


def test_curve_scaling_without_weighings_returns_standard(flock_factory):
    prediction = predict_sale_weight(flock_factory([None, None]), 2, Method.CURVE_SCALING)
    assert prediction.point_kg == pytest.approx(float(STANDARD.weight_at(42)))
    assert prediction.n_points_used == 0
    assert any("breed standard" in note for note in prediction.notes)


def test_fixed_interval_is_used_and_reported_without_calibration(flock_factory):
    prediction = predict_sale_weight(flock_factory(_standard_weights(1.0)), 3, "curve_scaling")
    assert prediction.lo_kg == pytest.approx(prediction.point_kg * 0.9)
    assert prediction.hi_kg == pytest.approx(prediction.point_kg * 1.1)
    assert any("fixed ±10%" in note for note in prediction.notes)


def test_empirical_interval_from_enough_residuals(flock_factory):
    calibration = ResidualCalibration("synthetic")
    for r in np.linspace(-0.05, 0.05, 41):
        calibration.add("curve_scaling", 3, r)
    prediction = predict_sale_weight(
        flock_factory(_standard_weights(1.0)), 3, "curve_scaling", calibration=calibration
    )
    assert prediction.lo_kg == pytest.approx(prediction.point_kg * 0.955)
    assert prediction.hi_kg == pytest.approx(prediction.point_kg * 1.045)
    assert any("synthetic" in note for note in prediction.notes)


def test_too_few_residuals_fall_back_to_fixed_interval(flock_factory):
    calibration = ResidualCalibration("synthetic")
    calibration.add("curve_scaling", 3, 0.01)
    prediction = predict_sale_weight(
        flock_factory(_standard_weights(1.0)), 3, "curve_scaling", calibration=calibration
    )
    assert prediction.hi_kg == pytest.approx(prediction.point_kg * 1.1)


# --------------------------------------------------------------------------- #
# Method 2: Gompertz
# --------------------------------------------------------------------------- #


def _gompertz_flock(flock_factory, weeks: int, A: float = 5.5, k: float = 0.042):
    w0 = STANDARD.hatch_weight_kg
    ages = WEEK_AGES[:weeks]
    weights = gompertz_anchored(ages, A, k, w0) * (1 + 0.002 * np.cos(ages))  # near-noiseless
    return flock_factory(list(weights)), float(gompertz_anchored(42, A, k, w0))


@pytest.mark.parametrize("cutoff", [3, 4])
def test_gompertz_recovers_true_sale_weight(flock_factory, cutoff):
    flock, true_kg = _gompertz_flock(flock_factory, weeks=6)
    prediction = predict_sale_weight(flock, cutoff, Method.GOMPERTZ)
    assert prediction.method is Method.GOMPERTZ
    assert prediction.point_kg == pytest.approx(true_kg, rel=0.03)
    assert prediction.lo_kg <= prediction.point_kg <= prediction.hi_kg
    assert prediction.n_points_used == cutoff
    assert prediction.forecast is not None
    assert prediction.forecast["age_days"].iloc[-1] == 42


def test_gompertz_falls_back_with_too_few_weighings(flock_factory):
    flock = flock_factory([0.15, None, 0.7, None])
    prediction = predict_sale_weight(flock, 4, Method.GOMPERTZ)
    assert prediction.method is Method.CURVE_SCALING
    assert prediction.requested_method is Method.GOMPERTZ
    assert "needs at least 3" in prediction.fallback_reason


def test_gompertz_falls_back_on_absurd_extrapolation(flock_factory):
    # Weights that nearly stop growing: the fitted curve predicts a sale weight
    # far below the plausible range.
    flock = flock_factory([0.15, 0.17, 0.18])
    prediction = predict_sale_weight(flock, 3, Method.GOMPERTZ)
    assert prediction.used_fallback
    assert "outside the plausible" in prediction.fallback_reason


def test_gompertz_falls_back_on_non_convergence(flock_factory, monkeypatch):
    def fail(*args, **kwargs):
        raise GrowthFitError("simulated non-convergence")

    monkeypatch.setattr(gompertz_module, "fit_gompertz_anchored", fail)
    flock, _ = _gompertz_flock(flock_factory, weeks=4)
    prediction = predict_sale_weight(flock, 4, Method.GOMPERTZ)
    assert prediction.method is Method.CURVE_SCALING
    assert "simulated non-convergence" in prediction.fallback_reason


# --------------------------------------------------------------------------- #
# API behaviour
# --------------------------------------------------------------------------- #


def test_cutoff_hides_future_weeks(flock_factory):
    weights = _standard_weights(1.0)
    changed = weights.copy()
    changed[4] *= 1.5  # week 5 changes, cutoff is week 3
    a = predict_sale_weight(flock_factory(weights), 3, Method.GOMPERTZ)
    b = predict_sale_weight(flock_factory(changed), 3, Method.GOMPERTZ)
    assert a.point_kg == b.point_kg


def test_no_records_before_cutoff_is_an_error(flock_factory):
    with pytest.raises(ValueError, match="no records"):
        predict_sale_weight(flock_factory([0.2]), 0)


def test_registry_lists_both_methods():
    assert set(available_methods()) == {Method.CURVE_SCALING, Method.GOMPERTZ}
