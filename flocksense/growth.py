"""The Gompertz growth curve and how it is fitted.

Gompertz model of live weight against age::

    W(t) = A · exp(−b · exp(−k · t))

- ``t``: age in days
- ``A``: asymptotic (mature) weight in kg, the weight the curve levels off at
- ``b``: dimensionless; sets the weight at hatch, since ``W(0) = A · e^(−b)``
- ``k``: growth-rate constant per day; larger means the curve rises sooner

The curve is S-shaped: slow at first, fastest at the inflection point
``t* = ln(b) / k`` (where ``W = A / e``), then slowing. It is the standard
growth model in poultry science.

**Anchoring the hatch weight.** A farm flock usually has only 3 to 4 weighings
when a forecast is needed. Fitting three free parameters to three points
leaves no degrees of freedom, so the parameter uncertainty cannot be estimated.
Every flock, however, starts from day-old chicks whose weight is known from the
breed standard (``W0``). Fixing ``W(0) = W0`` gives ``b = ln(A / W0)``, which
leaves two free parameters (``A``, ``k``) and makes the fit stable with few points.
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.optimize import OptimizeWarning, curve_fit


class GrowthFitError(RuntimeError):
    """The optimiser failed or returned an unusable result."""


def gompertz(t: ArrayLike, A: float, b: float, k: float) -> NDArray[np.float64]:
    """Gompertz weight (kg) at age ``t`` (days): ``A · exp(−b · exp(−k·t))``."""
    t = np.asarray(t, dtype=float)
    return A * np.exp(-b * np.exp(-k * t))


def anchored_b(A: float | NDArray, w0: float) -> float | NDArray:
    """``b`` that makes the curve pass through hatch weight ``w0``: ``b = ln(A / w0)``."""
    return np.log(np.asarray(A, dtype=float) / w0)


def gompertz_anchored(t: ArrayLike, A: float, k: float, w0: float) -> NDArray[np.float64]:
    """Gompertz curve with ``W(0) = w0`` fixed, so only ``A`` and ``k`` are free."""
    return gompertz(t, A, anchored_b(A, w0), k)


@dataclass(frozen=True)
class GompertzParams:
    """Parameters of a full Gompertz curve (A in kg, b dimensionless, k per day)."""

    A: float
    b: float
    k: float

    def weight(self, t: ArrayLike) -> NDArray[np.float64]:
        return gompertz(t, self.A, self.b, self.k)

    @property
    def hatch_weight_kg(self) -> float:
        return float(self.A * np.exp(-self.b))


@dataclass(frozen=True)
class AnchoredFit:
    """Result of an anchored fit: estimates, their covariance and the anchor."""

    A: float
    k: float
    w0: float
    covariance: NDArray[np.float64]  # 2×2, order (A, k)
    n_points: int

    def weight(self, t: ArrayLike) -> NDArray[np.float64]:
        return gompertz_anchored(t, self.A, self.k, self.w0)

    @property
    def params(self) -> GompertzParams:
        return GompertzParams(A=self.A, b=float(anchored_b(self.A, self.w0)), k=self.k)


def _run_curve_fit(func, ages, weights, p0, bounds, max_iterations):
    """Call ``curve_fit``, turning warnings and failures into ``GrowthFitError``."""
    with warnings.catch_warnings():
        warnings.simplefilter("error", OptimizeWarning)
        try:
            return curve_fit(func, ages, weights, p0=p0, bounds=bounds, maxfev=max_iterations)
        except (RuntimeError, ValueError, OptimizeWarning) as exc:
            raise GrowthFitError(f"Gompertz fit did not converge: {exc}") from exc


def fit_gompertz_free(ages_days: ArrayLike, weights_kg: ArrayLike) -> GompertzParams:
    """Fit all three Gompertz parameters, e.g. to a breed-standard table.

    Used to get sensible starting values and bounds for flock fits.
    """
    ages = np.asarray(ages_days, dtype=float)
    weights = np.asarray(weights_kg, dtype=float)
    p0 = (weights.max() * 2.0, 4.0, 0.03)
    bounds = ([weights.max() * 0.5, 0.1, 1e-4], [weights.max() * 20.0, 50.0, 1.0])
    params, _ = _run_curve_fit(gompertz, ages, weights, p0, bounds, 20000)
    return GompertzParams(*map(float, params))


def fit_gompertz_anchored(
    ages_days: ArrayLike,
    weights_kg: ArrayLike,
    w0: float,
    p0: tuple[float, float],
    bounds: tuple[tuple[float, float], tuple[float, float]],
    max_iterations: int = 5000,
) -> AnchoredFit:
    """Fit ``A`` and ``k`` with the hatch weight fixed at ``w0``.

    Args:
        ages_days, weights_kg: observed (age, average weight) pairs.
        w0: hatch weight in kg (from the breed standard).
        p0: starting values ``(A, k)``.
        bounds: ``((A_min, k_min), (A_max, k_max))``.
        max_iterations: function-evaluation limit for the optimiser.

    Raises:
        GrowthFitError: on non-convergence, or when the covariance is not finite
            (the data cannot pin down the parameters).
    """
    ages = np.asarray(ages_days, dtype=float)
    weights = np.asarray(weights_kg, dtype=float)
    if ages.size < 3:
        raise GrowthFitError(f"Need at least 3 weighed points, got {ages.size}.")

    def model(t, A, k):
        return gompertz_anchored(t, A, k, w0)

    params, cov = _run_curve_fit(model, ages, weights, p0, bounds, max_iterations)
    if not np.all(np.isfinite(cov)):
        raise GrowthFitError(
            "Parameter covariance is not finite; the data cannot pin down the growth curve."
        )
    return AnchoredFit(
        A=float(params[0]),
        k=float(params[1]),
        w0=w0,
        covariance=np.asarray(cov),
        n_points=int(ages.size),
    )
