"""Metric formulas checked against a small example computed by hand.

Example flock: 100 chicks placed.

| week | avg_weight_kg | feed_kg | deaths |
|------|---------------|---------|--------|
| 1    | 0.20          | 20      | 2      |
| 2    | (not weighed) | 40      | 1      |
| 3    | 0.80          | 60      | 2      |

Hand calculations are written next to each assertion.
"""

import numpy as np
import pandas as pd
import pytest

from flocksense.metrics import METRIC_COLUMNS, compute_weekly_metrics, latest_summary


@pytest.fixture
def metrics() -> pd.DataFrame:
    weekly = pd.DataFrame(
        {
            "week": [1, 2, 3],
            "avg_weight_kg": [0.20, np.nan, 0.80],
            "feed_kg": [20.0, 40.0, 60.0],
            "deaths": [2, 1, 2],
        }
    )
    return compute_weekly_metrics(weekly, chicks_placed=100)


def test_columns_and_order(metrics):
    assert tuple(metrics.columns) == METRIC_COLUMNS


def test_bird_counts_and_livability(metrics):
    assert metrics["birds_alive"].tolist() == [98, 97, 95]  # 100−2, −1, −2
    assert metrics["birds_alive_start"].tolist() == [100, 98, 97]
    assert metrics["livability_pct"].tolist() == [98.0, 97.0, 95.0]


def test_mortality(metrics):
    # weekly: 2/100, 1/98, 2/97 (× 100)
    assert metrics["weekly_mortality_pct"].tolist() == pytest.approx([2.0, 100 / 98, 200 / 97])
    assert metrics["cum_mortality_pct"].tolist() == [2.0, 3.0, 5.0]


def test_feed_per_bird_uses_average_birds_alive(metrics):
    # mid-week populations: 99, 97.5, 96 -> running means 99, 98.25, 97.5
    assert metrics["avg_birds_alive"].tolist() == pytest.approx([99.0, 98.25, 97.5])
    # cumulative feed 20, 60, 120 divided by those
    assert metrics["cum_feed_per_bird_kg"].tolist() == pytest.approx(
        [20 / 99, 60 / 98.25, 120 / 97.5]
    )


def test_adg_only_between_weighed_weeks(metrics):
    adg = metrics["adg_g_per_day"]
    assert np.isnan(adg[0])  # first weighing: no earlier weight
    assert np.isnan(adg[1])  # not weighed
    assert adg[2] == pytest.approx((0.80 - 0.20) / (21 - 7) * 1000)  # 42.857 g/day


def test_fcr_only_on_weighed_weeks(metrics):
    fcr = metrics["fcr"]
    assert fcr[0] == pytest.approx(20 / (98 * 0.20))  # 1.0204
    assert np.isnan(fcr[1])
    assert fcr[2] == pytest.approx(120 / (95 * 0.80))  # 1.5789


def test_epef(metrics):
    # week 3: (95 × 0.80) / (21 × 1.578947) × 100 = 229.2
    assert metrics["epef"][2] == pytest.approx(95 * 0.80 / (21 * (120 / 76)) * 100)
    assert np.isnan(metrics["epef"][1])


def test_latest_summary_uses_last_weighed_week_for_fcr(metrics):
    summary = latest_summary(metrics)
    assert summary["birds_alive"] == 95
    assert summary["fcr_week"] == 3
    assert summary["fcr"] == pytest.approx(120 / 76)


def test_all_birds_dead_gives_nan_not_division_error():
    weekly = pd.DataFrame({"week": [1], "avg_weight_kg": [0.2], "feed_kg": [5.0], "deaths": [10]})
    out = compute_weekly_metrics(weekly, chicks_placed=10)
    assert out["birds_alive"].iloc[0] == 0
    assert np.isnan(out["fcr"].iloc[0])
