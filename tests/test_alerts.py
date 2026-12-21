"""Alert rules fire exactly at their configured thresholds, with farmer-readable messages."""

import numpy as np
import pandas as pd
import pytest

from flocksense.alerts import (
    AlertType,
    Severity,
    evaluate_alerts,
    feed_efficiency_alerts,
    growth_alerts,
    mortality_alerts,
)
from flocksense.config import get_settings
from flocksense.metrics import compute_weekly_metrics
from flocksense.standards import BreedStandard, get_standard

CFG = get_settings().alerts


@pytest.fixture
def standard() -> BreedStandard:
    table = pd.DataFrame(
        {
            "age_days": [0, 7, 14, 21, 28],
            "body_weight_kg": [0.04, 0.2, 0.5, 0.9, 1.4],
            "cum_feed_kg_per_bird": [0.0, 0.2, 0.6, 1.2, 2.0],
            "source": "test",
            "source_year": 2025,
        }
    )
    return BreedStandard(breed="ross_308", table=table, source="test", is_placeholder=False)


def _metrics(deaths, weights=None, feed=None, chicks=1000):
    n = len(deaths)
    weekly = pd.DataFrame(
        {
            "week": range(1, n + 1),
            "avg_weight_kg": weights if weights is not None else [np.nan] * n,
            "feed_kg": feed if feed is not None else [100.0] * n,
            "deaths": deaths,
        }
    )
    return compute_weekly_metrics(weekly, chicks_placed=chicks)


def test_mortality_above_one_percent_of_alive_fires():
    alerts = mortality_alerts(_metrics([5, 11, 3]), CFG)  # 11 / 995 = 1.1 %
    assert [a.week for a in alerts] == [2]
    assert alerts[0].type is AlertType.MORTALITY_SPIKE
    assert "Deaths jumped in week 2" in alerts[0].message


def test_mortality_exactly_at_threshold_does_not_fire():
    assert mortality_alerts(_metrics([10], chicks=1000), CFG) == []  # exactly 1.0 %


def test_mortality_above_twice_trailing_mean_fires():
    # weeks 1-2 average 2 deaths; week 3 has 5 (> 2 x 2) but only 0.5 % of the flock
    alerts = mortality_alerts(_metrics([2, 2, 5]), CFG)
    assert [a.week for a in alerts] == [3]
    assert "usual" in alerts[0].message


def test_tiny_counts_do_not_trigger_the_trailing_rule():
    assert mortality_alerts(_metrics([0, 0, 2]), CFG) == []  # 2 < min deaths (3)


def test_high_mortality_is_high_severity():
    alerts = mortality_alerts(_metrics([30]), CFG)  # 3 % > 2 %
    assert alerts[0].severity is Severity.HIGH


def test_growth_lag_below_90_percent(standard):
    metrics = _metrics([0, 0, 0], weights=[0.19, 0.44, 0.70])  # 95 %, 88 %, 78 %
    alerts = growth_alerts(metrics, standard, CFG)
    assert [(a.week, a.severity) for a in alerts] == [(2, Severity.MEDIUM), (3, Severity.HIGH)]
    assert "88%" in alerts[0].message


def test_growth_lag_ignores_unweighed_weeks(standard):
    metrics = _metrics([0, 0], weights=[np.nan, np.nan])
    assert growth_alerts(metrics, standard, CFG) == []


def test_feed_efficiency_alert(standard):
    # Week 2: standard FCR = 0.6 / 0.5 = 1.2. Flock FCR = 720 / (1000 × 0.5) = 1.44 → ratio 1.2.
    metrics = _metrics([0, 0], weights=[np.nan, 0.5], feed=[300.0, 420.0])
    alerts = feed_efficiency_alerts(metrics, standard, CFG)
    assert [a.week for a in alerts] == [2]
    assert alerts[0].severity is Severity.MEDIUM
    assert "1.44 kg of feed per kg" in alerts[0].message


def test_good_flock_has_no_alerts():
    standard = get_standard("ross_308")
    ages = np.arange(1, 7) * 7
    weights = standard.weight_at(ages)
    feed = np.diff(standard.cum_feed_at(np.concatenate([[0], ages]))) * 1000
    metrics = _metrics([3, 2, 2, 2, 2, 2], weights=list(weights), feed=list(feed))
    assert evaluate_alerts(metrics, standard, CFG) == []


def test_alert_dict_has_the_four_documented_keys():
    alert = mortality_alerts(_metrics([30]), CFG)[0].as_dict()
    assert set(alert) == {"week", "type", "severity", "message"}
    assert alert["type"] == "mortality_spike"
