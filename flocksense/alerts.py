"""Rule-based, explainable early warnings.

Each rule is a simple threshold from ``config.yaml``, so the farmer (and a
reviewer) can see exactly why an alert fired. No black box.

Rules:

- **Mortality spike**: weekly deaths > ``pct_of_alive_threshold`` % of birds
  alive at the start of the week, **or** > ``trailing_mean_multiplier`` × the
  mean weekly deaths of all earlier weeks (only when deaths ≥
  ``min_deaths_for_trailing_rule``, so 2 deaths after a week of 0 is not a spike).
  A week whose deaths were not recorded raises nothing and is left out of the mean.
- **Growth lag**: weighed weight < ``pct_of_standard_threshold`` % of the breed
  standard at that age.
- **Feed efficiency**: FCR > standard-implied FCR × ``fcr_ratio_threshold``,
  where the standard-implied FCR is the standard's cumulative feed per bird
  divided by its body weight at the same age.

Each alert is ``{week, type, severity, message}``; the message is written for a
farmer, not an analyst.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import StrEnum

import numpy as np
import pandas as pd

from flocksense.config import AlertsConfig
from flocksense.standards import BreedStandard, pct_of_standard


class AlertType(StrEnum):
    MORTALITY_SPIKE = "mortality_spike"
    GROWTH_LAG = "growth_lag"
    FEED_EFFICIENCY = "feed_efficiency"


class Severity(StrEnum):
    MEDIUM = "medium"
    HIGH = "high"


@dataclass(frozen=True)
class Alert:
    week: int
    type: AlertType
    severity: Severity
    message: str

    def as_dict(self) -> dict[str, str | int]:
        return {k: (v.value if isinstance(v, StrEnum) else v) for k, v in asdict(self).items()}


def mortality_alerts(metrics: pd.DataFrame, cfg: AlertsConfig) -> list[Alert]:
    """Mortality-spike alerts, one per affected week."""
    rules = cfg.mortality
    trailing_mean = metrics["deaths"].astype(float).expanding().mean().shift(1)
    alerts = []
    for i, row in metrics[metrics["deaths"].notna()].iterrows():
        deaths, pct = int(row["deaths"]), float(row["weekly_mortality_pct"])
        above_pct = pct > rules.pct_of_alive_threshold
        prior = trailing_mean[i]
        above_trend = (
            not np.isnan(prior)
            and deaths >= rules.min_deaths_for_trailing_rule
            and deaths > rules.trailing_mean_multiplier * prior
        )
        if not (above_pct or above_trend):
            continue
        reason = (
            f"{pct:.1f}% of the flock"
            if above_pct
            else f"more than {rules.trailing_mean_multiplier:g}x the usual {prior:.1f} per week"
        )
        alerts.append(
            Alert(
                week=int(row["week"]),
                type=AlertType.MORTALITY_SPIKE,
                severity=Severity.HIGH if pct > rules.high_severity_pct else Severity.MEDIUM,
                message=(
                    f"Deaths jumped in week {int(row['week'])}: {deaths} birds died ({reason}). "
                    "Check for heat stress, disease, or problems with water and feed."
                ),
            )
        )
    return alerts


def growth_alerts(metrics: pd.DataFrame, standard: BreedStandard, cfg: AlertsConfig) -> list[Alert]:
    """Growth-lag alerts for weighed weeks below the breed standard."""
    rules = cfg.growth
    in_range = metrics[metrics["age_days"].between(standard.min_age, standard.max_age)]
    pct = pct_of_standard(in_range, standard)
    benchmark = "the average of the available breeds" if standard.is_averaged else "the breed"
    alerts = []
    for i, row in in_range.iterrows():
        if np.isnan(pct[i]) or pct[i] >= rules.pct_of_standard_threshold:
            continue
        expected = float(standard.weight_at(row["age_days"]))
        alerts.append(
            Alert(
                week=int(row["week"]),
                type=AlertType.GROWTH_LAG,
                severity=(
                    Severity.HIGH
                    if pct[i] < rules.high_severity_pct_of_standard
                    else Severity.MEDIUM
                ),
                message=(
                    f"Birds are growing slowly: in week {int(row['week'])} they weighed "
                    f"{row['avg_weight_kg']:.2f} kg, {pct[i]:.0f}% of the {expected:.2f} kg "
                    f"expected for {benchmark}. Check feed quality and quantity, water supply, "
                    "brooding temperature and stocking density."
                ),
            )
        )
    return alerts


def feed_efficiency_alerts(
    metrics: pd.DataFrame, standard: BreedStandard, cfg: AlertsConfig
) -> list[Alert]:
    """Alerts for weighed weeks whose FCR is well above the standard-implied FCR."""
    rules = cfg.feed_efficiency
    rows = metrics[
        metrics["fcr"].notna() & metrics["age_days"].between(standard.min_age, standard.max_age)
    ]
    alerts = []
    for _, row in rows.iterrows():
        expected_fcr = float(standard.fcr_at(row["age_days"]))
        ratio = row["fcr"] / expected_fcr
        if ratio <= rules.fcr_ratio_threshold:
            continue
        alerts.append(
            Alert(
                week=int(row["week"]),
                type=AlertType.FEED_EFFICIENCY,
                severity=(
                    Severity.HIGH if ratio > rules.high_severity_fcr_ratio else Severity.MEDIUM
                ),
                message=(
                    f"Feed is not turning into weight well in week {int(row['week'])}: "
                    f"{row['fcr']:.2f} kg of feed per kg of bird, against about "
                    f"{expected_fcr:.2f} for the breed standard. Check for feed wastage or "
                    "spillage, feed quality, and sick birds."
                ),
            )
        )
    return alerts


def evaluate_alerts(
    metrics: pd.DataFrame, standard: BreedStandard, cfg: AlertsConfig
) -> list[Alert]:
    """Run every rule and return the alerts sorted by week, most severe first."""
    alerts = (
        mortality_alerts(metrics, cfg)
        + growth_alerts(metrics, standard, cfg)
        + feed_efficiency_alerts(metrics, standard, cfg)
    )
    return sorted(alerts, key=lambda a: (a.week, a.severity is not Severity.HIGH, a.type.value))
