"""One step per week, from chick to selling day: the data for the birds and the bars.

Pure functions (no Streamlit). Each bird is sized by its weight. Weeks nobody
weighed, and weeks still to come, borrow the normal weight for their size only:
they are drawn as shadows (or with no number), so no weight is ever made up.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from flocksense.analysis import FlockAnalysis
from flocksense.schemas import DAYS_PER_WEEK
from flocksense.ui.words import sale_week

_SMALLEST = 0.3  # keeps a day-old chick visible


class Stage(StrEnum):
    PAST = "past"
    NOW = "now"
    AHEAD = "ahead"


@dataclass(frozen=True)
class Step:
    """One week. ``size`` is the bird's width relative to the biggest bird."""

    week: int
    stage: Stage
    size: float
    label: str
    weight: str  # "" when there is nothing recorded or predicted
    kg: float | None  # recorded, or predicted for selling day
    normal_kg: float

    @property
    def age_days(self) -> int:
        return self.week * DAYS_PER_WEEK


def build(analysis: FlockAnalysis) -> list[Step]:
    """The line-up for the hero panel, oldest week first."""
    now = analysis.summary["week"]
    last = max(sale_week(analysis), now)
    recorded = analysis.metrics.set_index("week")["avg_weight_kg"].dropna()
    standard = analysis.standard

    weights, normal = {}, {}
    for week in range(1, last + 1):
        age = min(week * DAYS_PER_WEEK, standard.max_age)
        normal[week] = float(standard.weight_at(age))
        weights[week] = float(recorded.get(week, normal[week]))
    forecast = analysis.prediction.point_kg if analysis.prediction and last > now else None
    if forecast:
        weights[last] = forecast

    biggest = max(weights.values())
    steps = []
    for week, weight in weights.items():
        stage = Stage.NOW if week == now else Stage.PAST if week < now else Stage.AHEAD
        text = f"{weight:.2f}" if week in recorded.index else ""
        if week == last and stage is Stage.AHEAD:
            text = f"{forecast:.2f}" if forecast else "?"
        label = "Now" if stage is Stage.NOW else "Sell" if week == last else f"Wk {week}"
        # Weight grows with the cube of length, so the cube root draws birds to scale.
        size = max((weight / biggest) ** (1 / 3), _SMALLEST)
        known = weight if week in recorded.index or (forecast and week == last) else None
        steps.append(Step(week, stage, size, label, text, known, normal[week]))
    return steps
