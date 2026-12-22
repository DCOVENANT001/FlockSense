"""Shared types for every prediction method.

Every method receives the same ``PredictionContext`` and returns the same
``Prediction``, so the app, the backtest and the README treat all methods
alike, and a new method (for example gradient boosting once there are enough
real flocks) only has to satisfy the ``Predictor`` protocol.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import TYPE_CHECKING, Protocol

import pandas as pd

from flocksense.config import PredictionConfig
from flocksense.dataset import FlockData
from flocksense.standards import BreedStandard

if TYPE_CHECKING:
    from flocksense.predict.calibration import ResidualCalibration


class Method(StrEnum):
    """Available forecasting methods. Add new methods here and in ``api._REGISTRY``."""

    CURVE_SCALING = "curve_scaling"
    GOMPERTZ = "gompertz"


METHOD_LABELS: dict[Method, str] = {
    Method.CURVE_SCALING: "Breed-standard scaling",
    Method.GOMPERTZ: "Gompertz growth curve",
}


class PredictionUnavailable(Exception):  # noqa: N818 (a signal, not an error)
    """A method cannot produce a trustworthy forecast; the reason is the message.

    The API catches this and falls back to curve scaling, reporting the reason.
    """


@dataclass(frozen=True)
class PredictionContext:
    """Everything a method may use. ``flock`` already hides weeks after the cutoff."""

    flock: FlockData
    cutoff_week: int
    target_age_days: int
    standard: BreedStandard
    settings: PredictionConfig
    calibration: ResidualCalibration | None = None

    @property
    def weighed(self) -> pd.DataFrame:
        return self.flock.weighed


@dataclass(frozen=True)
class Prediction:
    """A sale-weight forecast with its 90 % interval and provenance.

    Attributes:
        point_kg, lo_kg, hi_kg: forecast average live weight at sale age, and
            the lower and upper interval bounds (kg/bird).
        method: the method that produced the numbers.
        requested_method: the method that was asked for (differs on fallback).
        n_points_used: number of weighed weeks the method used.
        cutoff_week: last week of records the forecast could see.
        target_age_days: sale age being forecast.
        fallback_reason: why the requested method was not used, if it was not.
        notes: plain-English caveats (e.g. "interval is a fixed ±10 %").
        forecast: curve for plotting with columns ``age_days``, ``weight_kg``,
            ``lo_kg``, ``hi_kg``.
        rough: True when the breed is unknown, so the range is a wide, fixed one.
    """

    point_kg: float
    lo_kg: float
    hi_kg: float
    method: Method
    requested_method: Method
    n_points_used: int
    cutoff_week: int
    target_age_days: int
    fallback_reason: str | None = None
    notes: tuple[str, ...] = ()
    forecast: pd.DataFrame | None = field(default=None, repr=False, compare=False)
    rough: bool = False

    @property
    def used_fallback(self) -> bool:
        return self.method is not self.requested_method

    def contains(self, actual_kg: float) -> bool:
        """True if ``actual_kg`` lies inside the interval."""
        return self.lo_kg <= actual_kg <= self.hi_kg


class Predictor(Protocol):
    """Interface every forecasting method implements."""

    method: Method

    def predict(self, context: PredictionContext) -> Prediction:
        """Return a forecast, or raise ``PredictionUnavailable`` with the reason."""
        ...
