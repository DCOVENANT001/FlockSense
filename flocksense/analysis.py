"""One call that runs the whole pipeline for a flock.

The app, the report and the notebook all need the same bundle: metrics, % of
standard, forecast and alerts. Computing it in one place keeps them consistent.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from flocksense.alerts import Alert, evaluate_alerts
from flocksense.config import Settings, get_settings
from flocksense.dataset import FlockData
from flocksense.metrics import flock_metrics, latest_summary
from flocksense.predict import Method, Prediction, ResidualCalibration, predict_sale_weight
from flocksense.standards import BreedStandard, get_standard, pct_of_standard


@dataclass(frozen=True)
class FlockAnalysis:
    """Everything derived from one flock's records."""

    flock: FlockData
    standard: BreedStandard
    metrics: pd.DataFrame  # weekly metrics plus a pct_of_standard column
    summary: dict
    prediction: Prediction
    alerts: list[Alert]


def analyse_flock(
    flock: FlockData,
    cutoff_week: int | None = None,
    method: Method | str = Method.GOMPERTZ,
    calibration: ResidualCalibration | None = None,
    settings: Settings | None = None,
) -> FlockAnalysis:
    """Compute metrics, benchmark, forecast and alerts for ``flock``.

    ``cutoff_week`` defaults to the last recorded week. Alerts cover all
    recorded weeks; the forecast only sees weeks up to the cutoff.
    """
    settings = settings or get_settings()
    standard = get_standard(flock.breed)
    metrics = flock_metrics(flock)
    in_range = metrics["age_days"].between(standard.min_age, standard.max_age)
    metrics["pct_of_standard"] = pct_of_standard(metrics[in_range], standard).reindex(metrics.index)
    prediction = predict_sale_weight(
        flock,
        cutoff_week or flock.n_weeks,
        method,
        standard=standard,
        calibration=calibration,
        settings=settings.prediction,
    )
    return FlockAnalysis(
        flock=flock,
        standard=standard,
        metrics=metrics,
        summary=latest_summary(metrics),
        prediction=prediction,
        alerts=evaluate_alerts(metrics, standard, settings.alerts),
    )
