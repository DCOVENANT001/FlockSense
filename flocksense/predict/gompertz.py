"""Method 2: fit a Gompertz growth curve to the flock's own weighings.

Steps:

1. Require at least ``min_weighed_points`` weighings (3); otherwise fall back.
2. Start from the Gompertz curve fitted to the breed standard (``A₀``, ``k₀``)
   and fit the flock's ``A`` and ``k`` with the hatch weight fixed (see
   ``flocksense.growth``). Bounds keep ``A`` within a multiple of ``A₀`` and
   ``k`` within a plausible range, so the optimiser cannot wander off.
3. Point forecast: ``W(target_age)`` from the fitted curve.
4. **Sanity check**: if the forecast is outside a plausible % of the breed
   standard at sale age (config, 50 to 150 %), the extrapolation is rejected
   and the API falls back to curve scaling, reporting why.
5. **Interval (Monte Carlo)**: draw 2,000 parameter pairs from a multivariate
   normal with the fit's estimates and covariance, clip them to the bounds,
   compute each draw's weight at sale age and take the 5th and 95th percentiles.
   This turns uncertainty in the curve's parameters into uncertainty in kg.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from flocksense.growth import AnchoredFit, GrowthFitError, fit_gompertz_anchored, gompertz_anchored
from flocksense.predict.base import Method, Prediction, PredictionContext, PredictionUnavailable
from flocksense.predict.curve_scaling import last_recorded_age


def _bounds(context: PredictionContext) -> tuple[tuple[float, float], tuple[float, float]]:
    cfg = context.settings.gompertz
    a0 = context.standard.gompertz.A
    a_lo, a_hi = (a0 * m for m in cfg.asymptote_bounds_multiplier)
    k_lo, k_hi = cfg.rate_bounds_per_day
    return (a_lo, k_lo), (a_hi, k_hi)


def _fit(context: PredictionContext) -> AnchoredFit:
    cfg = context.settings.gompertz
    weighed = context.weighed
    if len(weighed) < cfg.min_weighed_points:
        raise PredictionUnavailable(
            f"Only {len(weighed)} weighed week(s) so far; the growth curve needs at least "
            f"{cfg.min_weighed_points}."
        )
    (a_lo, k_lo), (a_hi, k_hi) = _bounds(context)
    std = context.standard.gompertz
    p0 = (float(np.clip(std.A, a_lo, a_hi)), float(np.clip(std.k, k_lo, k_hi)))
    try:
        return fit_gompertz_anchored(
            weighed["age_days"],
            weighed["avg_weight_kg"],
            w0=context.standard.hatch_weight_kg,
            p0=p0,
            bounds=((a_lo, k_lo), (a_hi, k_hi)),
            max_iterations=cfg.max_fit_iterations,
        )
    except GrowthFitError as exc:
        raise PredictionUnavailable(f"The growth curve could not be fitted ({exc}).") from exc


def _check_plausible(context: PredictionContext, point_kg: float) -> None:
    low_pct, high_pct = context.settings.gompertz.plausible_pct_of_standard
    standard_kg = float(context.standard.weight_at(context.target_age_days))
    pct = point_kg / standard_kg * 100.0
    if not low_pct <= pct <= high_pct:
        raise PredictionUnavailable(
            f"The fitted curve predicts {point_kg:.2f} kg ({pct:.0f}% of the breed standard), "
            f"outside the plausible {low_pct:.0f} to {high_pct:.0f}% range, so it was not trusted."
        )


def _monte_carlo_curves(
    context: PredictionContext, fit: AnchoredFit, ages: np.ndarray
) -> np.ndarray:
    """Weights at ``ages`` for each parameter draw; shape ``(n_draws, len(ages))``."""
    cfg = context.settings.gompertz
    rng = np.random.default_rng(cfg.random_seed)
    draws = rng.multivariate_normal(
        [fit.A, fit.k], fit.covariance, size=cfg.monte_carlo_draws, check_valid="ignore"
    )
    (a_lo, k_lo), (a_hi, k_hi) = _bounds(context)
    a = np.clip(draws[:, 0], a_lo, a_hi)[:, None]
    k = np.clip(draws[:, 1], k_lo, k_hi)[:, None]
    curves = gompertz_anchored(ages[None, :], a, k, fit.w0)
    return curves[np.all(np.isfinite(curves), axis=1)]


class GompertzPredictor:
    """Gompertz fit with a Monte Carlo interval; raises ``PredictionUnavailable`` to fall back."""

    method = Method.GOMPERTZ

    def predict(self, context: PredictionContext) -> Prediction:
        cfg = context.settings
        fit = _fit(context)
        target = context.target_age_days
        point = float(fit.weight(target))
        _check_plausible(context, point)

        start = min(last_recorded_age(context), target)
        ages = np.arange(start, target + 1, dtype=float)
        curves = _monte_carlo_curves(context, fit, ages)
        if len(curves) < cfg.gompertz.monte_carlo_draws // 2:
            raise PredictionUnavailable("Too many Monte Carlo draws were unusable.")
        q = [cfg.interval_lower_quantile, cfg.interval_upper_quantile]
        band = np.quantile(curves, q, axis=0)
        lo, hi = float(band[0, -1]), float(band[1, -1])

        forecast = pd.DataFrame(
            {"age_days": ages, "weight_kg": fit.weight(ages), "lo_kg": band[0], "hi_kg": band[1]}
        )
        return Prediction(
            point_kg=point,
            lo_kg=min(lo, point),
            hi_kg=max(hi, point),
            method=self.method,
            requested_method=self.method,
            n_points_used=fit.n_points,
            cutoff_week=context.cutoff_week,
            target_age_days=target,
            notes=(
                f"Interval from {len(curves):,} Monte Carlo draws of the fitted curve's "
                "parameters; it reflects curve-fit uncertainty, not every source of error.",
            ),
            forecast=forecast,
        )
