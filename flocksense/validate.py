"""Leave-future-out backtest of the sale-weight forecasts.

For every *completed* flock (one with a recorded weight at sale age) and every
cutoff week (2, 3, 4), the forecast is made using **only the weeks up to the
cutoff** and compared with the weight actually recorded at sale age. This is
exactly the situation a farmer is in: forecasting the future from the past.

Reported per data source (synthetic / real), method and cutoff:

- **MAE** (kg): mean absolute error, ``mean(|predicted − actual|)``.
- **MAPE** (%): mean absolute percentage error, ``mean(|predicted − actual| / actual) × 100``.
- **Coverage** (%): share of flocks whose actual weight fell inside the 90 %
  interval. A well-calibrated 90 % interval covers about 90 % of flocks.
- **n_flocks** and how many forecasts **fell back** to curve scaling.

**No peeking at the answer.** Curve-scaling intervals are estimated from
backtest residuals. To avoid a flock grading its own interval, each flock's
interval is built from the *other* flocks' residuals only (leave-one-flock-out).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from flocksense.config import Settings
from flocksense.dataset import Dataset, FlockData
from flocksense.predict import Method, ResidualCalibration, predict_sale_weight
from flocksense.schemas import DAYS_PER_WEEK

SYNTHETIC, REAL = "synthetic", "real"


@dataclass
class BacktestResult:
    """Per-forecast rows, the summary table, skipped flocks and the calibration."""

    predictions: pd.DataFrame
    summary: pd.DataFrame
    skipped: dict[str, str] = field(default_factory=dict)
    calibration: ResidualCalibration | None = None


def actual_sale_weight(flock: FlockData) -> float | None:
    """Weight recorded at the target sale age, or ``None`` if not available."""
    if flock.target_sale_age_days % DAYS_PER_WEEK:
        return None
    sale_week = flock.target_sale_age_days // DAYS_PER_WEEK
    row = flock.weekly[flock.weekly["week"] == sale_week]
    if row.empty or pd.isna(row["avg_weight_kg"].iloc[0]):
        return None
    return float(row["avg_weight_kg"].iloc[0])


def _completed_flocks(dataset: Dataset) -> tuple[list[tuple[FlockData, float]], dict[str, str]]:
    completed, skipped = [], {}
    for flock in dataset:
        actual = actual_sale_weight(flock)
        if actual is None:
            skipped[flock.flock_id] = (
                f"no weight recorded at the sale age of {flock.target_sale_age_days} days"
            )
        else:
            completed.append((flock, actual))
    return completed, skipped


def _source(flock: FlockData) -> str:
    return SYNTHETIC if flock.is_synthetic else REAL


def _curve_scaling_calibration(
    completed: list[tuple[FlockData, float]], cutoffs: list[int], source: str
) -> tuple[ResidualCalibration, dict[tuple[str, int], int]]:
    """Residuals of curve scaling for every flock of ``source``, with each flock's index."""
    calibration = ResidualCalibration(data_source=source)
    index: dict[tuple[str, int], int] = {}
    method = Method.CURVE_SCALING.value
    for flock, actual in completed:
        if _source(flock) != source:
            continue
        for cutoff in cutoffs:
            point = predict_sale_weight(flock, cutoff, Method.CURVE_SCALING).point_kg
            index[(flock.flock_id, cutoff)] = len(calibration.get(method, cutoff))
            calibration.add(method, cutoff, actual / point - 1.0)
    return calibration, index


def run_backtest(
    dataset: Dataset, settings: Settings, methods: list[Method] | None = None
) -> BacktestResult:
    """Backtest every method at every configured cutoff on every completed flock."""
    methods = methods or list(Method)
    cutoffs = settings.backtest.cutoff_weeks
    completed, skipped = _completed_flocks(dataset)

    calibrations = {}
    for source in {_source(f) for f, _ in completed}:
        calibrations[source] = _curve_scaling_calibration(completed, cutoffs, source)

    rows = []
    for flock, actual in completed:
        source = _source(flock)
        calibration, index = calibrations[source]
        sale_week = flock.target_sale_age_days // DAYS_PER_WEEK
        for cutoff in (c for c in cutoffs if c < sale_week):
            own = index[(flock.flock_id, cutoff)]
            held_out = calibration.without(Method.CURVE_SCALING.value, cutoff, own)
            for method in methods:
                p = predict_sale_weight(flock, cutoff, method, calibration=held_out)
                rows.append(
                    {
                        "flock_id": flock.flock_id,
                        "data_source": source,
                        "method": method.value,
                        "method_used": p.method.value,
                        "cutoff_week": cutoff,
                        "n_points_used": p.n_points_used,
                        "predicted_kg": p.point_kg,
                        "lo_kg": p.lo_kg,
                        "hi_kg": p.hi_kg,
                        "actual_kg": actual,
                        "fell_back": p.used_fallback,
                        "fallback_reason": p.fallback_reason,
                    }
                )

    predictions = pd.DataFrame(rows)
    if not predictions.empty:
        predictions["error_kg"] = predictions["predicted_kg"] - predictions["actual_kg"]
        predictions["abs_pct_error"] = (
            predictions["error_kg"].abs() / predictions["actual_kg"] * 100.0
        )
        predictions["covered"] = predictions["lo_kg"].le(predictions["actual_kg"]) & predictions[
            "hi_kg"
        ].ge(predictions["actual_kg"])

    pooled = _pooled_calibration(calibrations)
    return BacktestResult(predictions, summarise(predictions), skipped, pooled)


def _pooled_calibration(calibrations: dict) -> ResidualCalibration | None:
    """One calibration for the app: real residuals if any, labelled with their source."""
    if not calibrations:
        return None
    sources = sorted(calibrations)
    pooled = ResidualCalibration(data_source=" + ".join(sources))
    for source in sources:
        for method, by_cutoff in calibrations[source][0].residuals.items():
            for cutoff, values in by_cutoff.items():
                for value in values:
                    pooled.add(method, cutoff, value)
    return pooled


def summarise(predictions: pd.DataFrame) -> pd.DataFrame:
    """MAE, MAPE, interval coverage and fallback count per source, method and cutoff."""
    columns = [
        "data_source",
        "method",
        "cutoff_week",
        "n_flocks",
        "mae_kg",
        "mape_pct",
        "coverage_90_pct",
        "n_fallbacks",
    ]
    if predictions.empty:
        return pd.DataFrame(columns=columns)
    grouped = predictions.groupby(["data_source", "method", "cutoff_week"])
    summary = grouped.agg(
        n_flocks=("flock_id", "nunique"),
        mae_kg=("error_kg", lambda e: float(np.mean(np.abs(e)))),
        mape_pct=("abs_pct_error", "mean"),
        coverage_90_pct=("covered", lambda c: float(np.mean(c) * 100.0)),
        n_fallbacks=("fell_back", "sum"),
    ).reset_index()
    return summary[columns]
