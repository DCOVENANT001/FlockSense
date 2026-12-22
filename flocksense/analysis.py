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
from flocksense.estimates import FeedEstimate, WeightSpread, feed_estimate, weight_spreads
from flocksense.metrics import flock_metrics, latest_summary
from flocksense.predict import Method, Prediction, ResidualCalibration, predict_sale_weight
from flocksense.schemas import Breed
from flocksense.standards import BreedStandard, get_standard, pct_of_standard


@dataclass(frozen=True)
class FlockAnalysis:
    """Everything derived from one flock's records.

    ``prediction`` is ``None`` when no forecast can be trusted yet;
    ``no_forecast_reason`` then says why.
    """

    flock: FlockData
    standard: BreedStandard
    metrics: pd.DataFrame  # weekly metrics plus a pct_of_standard column
    summary: dict
    prediction: Prediction | None
    alerts: list[Alert]
    feed_estimate: FeedEstimate | None = None
    weight_spreads: tuple[WeightSpread, ...] = ()
    no_forecast_reason: str | None = None

    @property
    def breed_confirmed(self) -> bool:
        return self.flock.breed is not Breed.UNKNOWN

    @property
    def weeks_without_deaths(self) -> list[int]:
        """Weeks whose deaths were not recorded."""
        return self.metrics.loc[self.metrics["deaths"].isna(), "week"].astype(int).tolist()


def _forecast(
    flock: FlockData, cutoff_week: int, method: Method, **kwargs
) -> tuple[Prediction | None, str | None]:
    """The forecast, or ``None`` and the reason.

    Scaling a breed's curve makes no sense when the breed is unknown, so such a
    flock is forecast only from a growth curve fitted to its own weighings. If
    that is not possible yet, no forecast is made instead of a weak one.
    """
    if flock.breed is not Breed.UNKNOWN:
        return predict_sale_weight(flock, cutoff_week, method, **kwargs), None
    prediction = predict_sale_weight(flock, cutoff_week, Method.GOMPERTZ, **kwargs)
    if prediction.used_fallback:
        return None, prediction.fallback_reason
    return prediction, None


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
    prediction, reason = _forecast(
        flock,
        cutoff_week or flock.n_weeks,
        Method(method),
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
        feed_estimate=feed_estimate(flock, metrics, standard, settings.assumptions),
        weight_spreads=tuple(weight_spreads(flock)),
        no_forecast_reason=reason,
    )
