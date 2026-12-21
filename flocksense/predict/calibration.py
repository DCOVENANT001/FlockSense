"""Empirical prediction intervals from backtest residuals.

A residual here is *relative*: ``r = actual / predicted − 1`` (e.g. +0.05 means
the flock ended 5 % heavier than forecast). Relative residuals let an error
learned on a 2.0 kg flock apply to a 2.6 kg flock.

Given residuals ``r₁ … rₙ`` for a method at a cutoff week, the 90 % interval
for a new point forecast ``p`` is ``[p · (1 + q₀.₀₅(r)), p · (1 + q₀.₉₅(r))]``,
where ``q`` is the empirical quantile. Residuals are kept per cutoff week
because forecasts made earlier are less accurate.

The calibration also records where the residuals came from (``synthetic``,
``real``), so an interval based on synthetic data is labelled as such.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np


@dataclass
class ResidualCalibration:
    """Relative residuals per method and cutoff week."""

    data_source: str
    residuals: dict[str, dict[int, list[float]]] = field(default_factory=dict)

    def add(self, method: str, cutoff_week: int, residual: float) -> None:
        self.residuals.setdefault(method, {}).setdefault(cutoff_week, []).append(float(residual))

    def get(self, method: str, cutoff_week: int) -> list[float]:
        return self.residuals.get(method, {}).get(cutoff_week, [])

    def without(self, method: str, cutoff_week: int, index: int) -> ResidualCalibration:
        """Copy with one residual removed (for leave-one-flock-out evaluation)."""
        copy = ResidualCalibration(
            self.data_source,
            {m: {c: list(v) for c, v in by_cut.items()} for m, by_cut in self.residuals.items()},
        )
        del copy.residuals[method][cutoff_week][index]
        return copy

    def interval(
        self,
        method: str,
        cutoff_week: int,
        point_kg: float,
        lower_q: float,
        upper_q: float,
        min_residuals: int,
    ) -> tuple[float, float] | None:
        """Empirical interval for ``point_kg``, or ``None`` if too few residuals."""
        values = np.asarray(self.get(method, cutoff_week))
        if values.size < min_residuals:
            return None
        lo_r, hi_r = np.quantile(values, [lower_q, upper_q])
        return point_kg * (1.0 + lo_r), point_kg * (1.0 + hi_r)

    def save(self, path: str | Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "data_source": self.data_source,
            "definition": "relative residual = actual / predicted - 1",
            "residuals": {
                m: {str(c): v for c, v in by_cut.items()} for m, by_cut in self.residuals.items()
            },
        }
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> ResidualCalibration | None:
        """Load a saved calibration, or ``None`` if the file does not exist."""
        path = Path(path)
        if not path.exists():
            return None
        payload = json.loads(path.read_text(encoding="utf-8"))
        residuals = {
            m: {int(c): list(v) for c, v in by_cut.items()}
            for m, by_cut in payload["residuals"].items()
        }
        return cls(data_source=payload["data_source"], residuals=residuals)
