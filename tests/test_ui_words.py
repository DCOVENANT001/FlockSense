"""Plain-words text, the SVG charts and the HTML helpers (no Streamlit needed)."""

import pandas as pd
import pytest

from flocksense.analysis import analyse_flock
from flocksense.predict import Method
from flocksense.ui import html, svg, words
from flocksense.ui.words import Tone, View


@pytest.fixture
def healthy(flock_factory):
    return analyse_flock(flock_factory([0.15, 0.40, 0.80, 1.30]), method=Method.CURVE_SCALING)


@pytest.mark.parametrize(
    ("pct", "phrase", "tone"),
    [
        (107.4, "7% bigger", Tone.GOOD),
        (100.6, "About normal", Tone.GOOD),
        (93.0, "7% smaller", Tone.WATCH),  # under normal but above the 90% alert line
        (85.0, "15% smaller", Tone.BAD),
    ],
)
def test_size_verdict(pct, phrase, tone):
    verdict = words.size_verdict(pct)
    assert (verdict.phrase, verdict.tone) == (phrase, tone)


@pytest.mark.parametrize(("fcr", "tone"), [(1.40, Tone.GOOD), (1.48, Tone.WATCH), (1.70, Tone.BAD)])
def test_feed_verdict_lower_is_better(fcr, tone):
    assert words.feed_verdict(fcr, normal_fcr=1.39).tone is tone


@pytest.mark.parametrize(
    ("pct", "text"),
    [(4.0, "about 4 in every 100"), (0.3, "fewer than 1 in every 100"), (0.0, "none")],
)
def test_per_hundred(pct, text):
    assert words.per_hundred(pct) == text


def test_day_month_has_no_leading_zero():
    assert words.day_month(pd.Timestamp("2025-09-01")) == "1 Sep"


def test_headline_is_calm_when_nothing_is_wrong(healthy):
    assert words.headline(healthy) == "Your birds are doing well."


def test_headline_flags_a_bad_latest_week(flock_factory):
    flock = flock_factory([0.15, 0.40, 0.80, 1.30], deaths=[0, 0, 0, 60])  # 6% in week 4
    assert words.headline(analyse_flock(flock)) == "Your birds need a look this week."


def test_checks_link_to_the_right_page_newest_first(flock_factory):
    flock = flock_factory([0.15, 0.40, 0.80, 1.30], deaths=[20, 0, 0, 30])
    rows = words.checks(analyse_flock(flock))
    assert [r.week for r in rows] == sorted((r.week for r in rows), reverse=True)
    assert {r.view for r in rows} == {View.BIRDS}
    assert rows[0].title == "More birds died in week 4"


def test_days_to_sale_counts_from_the_last_record(healthy):
    assert words.days_to_sale(healthy) == 42 - 28
    assert words.sale_week(healthy) == 6


def test_weight_chart_draws_normal_forecast_and_every_weigh_in(healthy):
    chart = svg.weight_chart(healthy)
    assert chart.startswith("<svg") and chart.endswith("</svg>")
    assert chart.count("<circle") == 4 + 1  # four weigh-ins plus the selling-day dot
    assert f"{healthy.prediction.point_kg:.2f} kg" in chart


def test_deaths_chart_marks_flagged_weeks_and_future_weeks(flock_factory):
    analysis = analyse_flock(flock_factory([0.15, 0.40, 0.80, 1.30], deaths=[30, 1, 1, 1]))
    chart = svg.deaths_chart(analysis)
    assert chart.count("<rect") == 6  # four recorded weeks plus two still to come
    assert chart.count('stroke-dasharray="3 3"') == 2
    assert "#FF9500" in chart  # week 1 raised a warning


def test_user_text_is_escaped():
    check = words.Check(1, "<script>x</script>", "a & b", View.BIRDS, urgent=False)
    row = html.check_row(check)
    assert "<script>" not in row and "&lt;script&gt;" in row and "a &amp; b" in row


def test_range_bar_puts_the_dot_inside_the_band():
    bar = html.range_bar(2.37, 2.64, 2.90)
    left = float(bar.split("left:")[1].split("%")[0])
    width = float(bar.split("width:")[1].split("%")[0])
    dot = float(bar.split("left:")[2].split("%")[0])
    assert left < dot < left + width
