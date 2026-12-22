"""Method 1 (baseline): scale the breed-standard curve to the flock.

Idea: if a flock has been running at 95 % of the breed standard, assume it
stays at 95 % and read the standard's sale-age weight.

1. For each weighed week *i*: ``ratio_i = observed_i / standard(age_i)``.
2. Combine the ratios with **recency weights** ``w_i = 0.5 ^ ((last_week − week_i) / h)``,
   where ``h`` is the half-life in weeks (config). The most recent weighing says
   most about where the flock is heading.
3. Average on the **log scale**: ``ratio = exp(Σ wᵢ · ln ratioᵢ / Σ wᵢ)``, so that
   being 10 % over and 10 % under cancel symmetrically.
4. Forecast: ``point = ratio × standard(target_age)``.

Interval: empirical quantiles of this method's backtest residuals at the same
cutoff week; if there are too few, a fixed ±10 % that is clearly reported.

**Unknown breed.** The curve is then the average of several breeds, which the backtest
does not cover, so the result is marked ``rough``, gets a wider fixed range and needs
a minimum number of weighings (all in config).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from flocksense.predict.base import Method, Prediction, PredictionContext, PredictionUnavailable
from flocksense.schemas import Breed


def last_recorded_age(context: PredictionContext) -> int:
    """Age in days at the end of the last week the forecast can see."""
    return int(context.flock.weekly["age_days"].max())


def recency_weights(weeks: np.ndarray, half_life_weeks: float) -> np.ndarray:
    """Weights that halve for every ``half_life_weeks`` before the latest week."""
    return 0.5 ** ((weeks.max() - weeks) / half_life_weeks)


def ratio_to_standard(context: PredictionContext) -> tuple[float, int]:
    """Recency-weighted geometric mean of observed / standard weight.

    Returns ``(ratio, n_points)``; with no weighings the ratio is 1.0 (the flock
    is assumed to follow the standard) and ``n_points`` is 0.
    """
    weighed = context.weighed
    if weighed.empty:
        return 1.0, 0
    ages = weighed["age_days"].to_numpy(float)
    ratios = weighed["avg_weight_kg"].to_numpy(float) / context.standard.weight_at(ages)
    weights = recency_weights(
        weighed["week"].to_numpy(float),
        context.settings.curve_scaling.recency_half_life_weeks,
    )
    return float(np.exp(np.average(np.log(ratios), weights=weights))), len(weighed)


class CurveScalingPredictor:
    """Breed-standard scaling. Always available, so it is the fallback method."""

    method = Method.CURVE_SCALING

    def predict(self, context: PredictionContext) -> Prediction:
        cfg = context.settings
        standard = context.standard
        if not standard.min_age <= context.target_age_days <= standard.max_age:
            raise PredictionUnavailable(
                f"Sale age {context.target_age_days} days is outside the breed standard "
                f"({standard.min_age:g} to {standard.max_age:g} days)."
            )

        ratio, n_points = ratio_to_standard(context)
        needed = cfg.curve_scaling.rough_min_weighed_points
        if context.flock.breed is Breed.UNKNOWN and n_points < needed:
            raise PredictionUnavailable(
                f"Only {n_points} weighed week(s) so far; a rough estimate needs {needed}."
            )
        point = ratio * float(standard.weight_at(context.target_age_days))
        rough = context.flock.breed is Breed.UNKNOWN
        interval, note = _rough_interval(context, point) if rough else _interval(context, point)
        notes = [note]
        if n_points == 0:
            notes.insert(0, "No weighings yet, so the forecast is simply the breed standard.")

        return Prediction(
            point_kg=point,
            lo_kg=float(interval[0]),
            hi_kg=float(interval[1]),
            method=self.method,
            requested_method=self.method,
            n_points_used=n_points,
            cutoff_week=context.cutoff_week,
            target_age_days=context.target_age_days,
            notes=tuple(notes),
            forecast=_forecast_curve(context, ratio, point, interval),
            rough=rough,
        )


def _interval(context: PredictionContext, point: float) -> tuple[tuple[float, float], str]:
    """Range from backtest errors, or a fixed one while there are too few; and a note."""
    cfg = context.settings
    if context.calibration is not None:
        interval = context.calibration.interval(
            Method.CURVE_SCALING.value,
            context.cutoff_week,
            point,
            cfg.interval_lower_quantile,
            cfg.interval_upper_quantile,
            cfg.curve_scaling.min_residuals_for_empirical_interval,
        )
        if interval is not None:
            source = context.calibration.data_source
            return interval, f"Interval estimated from backtest errors on {source} flocks."
    half = cfg.curve_scaling.fallback_relative_half_width
    return _fixed(point, half), (
        f"Interval is a fixed ±{half:.0%} because there are not yet enough backtest "
        "results to estimate it from data."
    )


def _rough_interval(context: PredictionContext, point: float) -> tuple[tuple[float, float], str]:
    half = context.settings.curve_scaling.rough_relative_half_width
    return _fixed(point, half), (
        f"Rough estimate: the breed is not known, so the range is a fixed ±{half:.0%} chosen "
        "by us, not measured from past flocks."
    )


def _fixed(point: float, half: float) -> tuple[float, float]:
    return point * (1 - half), point * (1 + half)


def _forecast_curve(
    context: PredictionContext, ratio: float, point: float, interval: tuple[float, float]
) -> pd.DataFrame:
    """Scaled standard from the cutoff age to sale age, for plotting.

    The band widens linearly from zero at the cutoff to the sale-age interval.
    Only the sale-age interval is calibrated; the band in between is a visual aid.
    """
    start = min(last_recorded_age(context), context.target_age_days)
    ages = np.arange(start, context.target_age_days + 1, dtype=float)
    weight = ratio * context.standard.weight_at(ages)
    span = max(context.target_age_days - start, 1)
    progress = (ages - start) / span
    lo_rel, hi_rel = interval[0] / point - 1, interval[1] / point - 1
    return pd.DataFrame(
        {
            "age_days": ages,
            "weight_kg": weight,
            "lo_kg": weight * (1 + lo_rel * progress),
            "hi_kg": weight * (1 + hi_rel * progress),
        }
    )
