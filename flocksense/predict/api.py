"""Public entry point: ``predict_sale_weight``.

Callers never import a method class directly. They ask for a ``Method``, and
the API runs it, catches ``PredictionUnavailable`` and falls back to curve
scaling, recording the reason so the app can show it to the farmer.
"""

from __future__ import annotations

from dataclasses import replace

from flocksense.config import PredictionConfig, get_settings
from flocksense.dataset import FlockData
from flocksense.predict.base import (
    Method,
    Prediction,
    PredictionContext,
    PredictionUnavailable,
    Predictor,
)
from flocksense.predict.calibration import ResidualCalibration
from flocksense.predict.curve_scaling import CurveScalingPredictor
from flocksense.predict.gompertz import GompertzPredictor
from flocksense.standards import BreedStandard, get_standard

# To add a method: implement Predictor in its own module and register it here.
_REGISTRY: dict[Method, Predictor] = {
    Method.CURVE_SCALING: CurveScalingPredictor(),
    Method.GOMPERTZ: GompertzPredictor(),
}
FALLBACK_METHOD = Method.CURVE_SCALING


def available_methods() -> list[Method]:
    """Methods that can be requested, in registry order."""
    return list(_REGISTRY)


def predict_sale_weight(
    flock: FlockData,
    cutoff_week: int,
    method: Method | str = Method.GOMPERTZ,
    *,
    standard: BreedStandard | None = None,
    calibration: ResidualCalibration | None = None,
    settings: PredictionConfig | None = None,
) -> Prediction:
    """Forecast average live weight at ``flock.target_sale_age_days``.

    Only records up to and including ``cutoff_week`` are used.

    Args:
        flock: the flock's metadata and weekly records.
        cutoff_week: last week of records the forecast may see (≥ 1).
        method: requested method; falls back to curve scaling if it cannot run.
        standard: breed standard to use (default: the flock's breed).
        calibration: backtest residuals for empirical intervals (optional).
        settings: prediction settings (default: from ``config.yaml``).

    Returns:
        A ``Prediction``. ``prediction.used_fallback`` and
        ``prediction.fallback_reason`` say whether and why the method changed.

    Raises:
        ValueError: if there are no records up to ``cutoff_week``.
    """
    method = Method(method)
    visible = flock.up_to_week(cutoff_week)
    if visible.n_weeks == 0:
        raise ValueError(f"Flock '{flock.flock_id}' has no records up to week {cutoff_week}.")

    context = PredictionContext(
        flock=visible,
        cutoff_week=cutoff_week,
        target_age_days=flock.target_sale_age_days,
        standard=standard or get_standard(flock.breed),
        settings=settings or get_settings().prediction,
        calibration=calibration,
    )
    try:
        return _REGISTRY[method].predict(context)
    except PredictionUnavailable as reason:
        if method is FALLBACK_METHOD:
            raise
        fallback = _REGISTRY[FALLBACK_METHOD].predict(context)
        return replace(fallback, requested_method=method, fallback_reason=str(reason))
