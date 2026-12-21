"""Sale-weight forecasting behind one interface.

Usage::

    from flocksense.predict import Method, predict_sale_weight

    prediction = predict_sale_weight(flock, cutoff_week=3, method=Method.GOMPERTZ)
    prediction.point_kg, prediction.lo_kg, prediction.hi_kg

See ``api.py`` for the entry point and ``base.py`` for the ``Predictor`` protocol
that new methods implement.
"""

from flocksense.predict.api import FALLBACK_METHOD, available_methods, predict_sale_weight
from flocksense.predict.base import (
    METHOD_LABELS,
    Method,
    Prediction,
    PredictionContext,
    PredictionUnavailable,
    Predictor,
)
from flocksense.predict.calibration import ResidualCalibration

__all__ = [
    "FALLBACK_METHOD",
    "METHOD_LABELS",
    "Method",
    "Prediction",
    "PredictionContext",
    "PredictionUnavailable",
    "Predictor",
    "ResidualCalibration",
    "available_methods",
    "predict_sale_weight",
]
