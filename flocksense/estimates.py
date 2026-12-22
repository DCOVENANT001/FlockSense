"""Estimates for flocks whose records are incomplete.

``metrics.py`` only reports what the records fully support. Some farmers count
feed in bags and know only the running total, so a feed figure needs assumed
values (bag size, chick weight). Those figures live here, apart from the
measured metrics, and never raise alerts. Every one is shown as an "estimate"
together with the assumptions behind it.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from flocksense.config import AssumptionsConfig
from flocksense.dataset import FlockData
from flocksense.standards import BreedStandard


@dataclass(frozen=True)
class FeedEstimate:
    """Feed used per kg gained since day 0, from a cumulative bag count."""

    age_days: int
    bags: float
    bag_kg: float
    chick_weight_kg: float
    birds: int  # placed minus *known* deaths
    avg_weight_kg: float
    gain_kg: float
    fcr: float
    reference_fcr: float | None  # same formula applied to the breed standard

    @property
    def feed_kg(self) -> float:
        return self.bags * self.bag_kg


@dataclass(frozen=True)
class WeightSpread:
    """Heaviest minus lightest bird weighed.

    This is **not** a CV: a CV needs every bird's weight, and the range grows
    with the number of birds weighed.
    """

    week: int
    low_kg: float
    avg_kg: float
    high_kg: float

    @property
    def spread_kg(self) -> float:
        return self.high_kg - self.low_kg

    @property
    def pct_of_avg(self) -> float:
        """Formula: ``(highest - lowest) / average x 100``."""
        return self.spread_kg / self.avg_kg * 100.0


def _reference_fcr(standard: BreedStandard, age_days: float, chick_kg: float) -> float | None:
    """The standard's feed per kg *gained*, so it is comparable with the estimate."""
    if not standard.min_age <= age_days <= standard.max_age:
        return None
    gain = float(standard.weight_at(age_days)) - chick_kg
    return float(standard.cum_feed_at(age_days)) / gain if gain > 0 else None


def feed_estimate(
    flock: FlockData, metrics: pd.DataFrame, standard: BreedStandard, assumed: AssumptionsConfig
) -> FeedEstimate | None:
    """Estimated cumulative FCR at the latest week with both a bag total and a weight.

    Formula: ``bags x bag_kg / (birds x avg_weight - chicks_placed x chick_weight)``.
    ``birds`` uses known deaths only. If more birds died, the true figure is higher.
    """
    weekly = flock.weekly
    if "cum_feed_bags" not in weekly:
        return None
    rows = weekly[weekly["cum_feed_bags"].notna() & weekly["avg_weight_kg"].notna()]
    if rows.empty:
        return None
    row = rows.iloc[-1]
    birds = int(metrics.loc[metrics["week"] == row["week"], "birds_alive"].iloc[0])
    chick_kg = assumed.chick_weight_kg
    gain = birds * row["avg_weight_kg"] - flock.chicks_placed * chick_kg
    if gain <= 0:
        return None
    age = int(row["age_days"])
    return FeedEstimate(
        age_days=age,
        bags=float(row["cum_feed_bags"]),
        bag_kg=assumed.feed_bag_kg,
        chick_weight_kg=chick_kg,
        birds=birds,
        avg_weight_kg=float(row["avg_weight_kg"]),
        gain_kg=float(gain),
        fcr=float(row["cum_feed_bags"] * assumed.feed_bag_kg / gain),
        reference_fcr=_reference_fcr(standard, age, chick_kg),
    )


def weight_spreads(flock: FlockData) -> list[WeightSpread]:
    """One entry per week with a lowest, average and highest weight."""
    columns = ["min_weight_kg", "avg_weight_kg", "max_weight_kg"]
    if not set(columns) <= set(flock.weekly.columns):
        return []
    rows = flock.weekly.dropna(subset=columns)
    return [
        WeightSpread(int(r.week), r.min_weight_kg, r.avg_weight_kg, r.max_weight_kg)
        for r in rows.itertuples()
    ]
