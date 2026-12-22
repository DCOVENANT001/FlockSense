"""Plain-words text, the SVG charts and the HTML helpers (no Streamlit needed)."""

import pandas as pd
import pytest

from flocksense.analysis import analyse_flock
from flocksense.predict import Method
from flocksense.ui import art, html, palette, svg, words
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


def test_day_month_has_no_leading_zero():
    assert words.day_month(pd.Timestamp("2025-09-01")) == "1 Sep"


def test_status_is_calm_when_nothing_is_wrong(healthy):
    status = words.status(healthy)
    assert (status.title, status.tone) == ("Your birds are doing well.", Tone.GOOD)
    assert "on selling day" in status.line


def test_status_on_selling_day_says_ready(flock_factory):
    flock = flock_factory([0.18, 0.45, 0.90, 1.45, 2.05, 2.65])
    assert words.status(analyse_flock(flock)).line == "They are ready to sell."


def test_status_shows_the_latest_problem_and_links_to_its_page(flock_factory):
    flock = flock_factory([0.15, 0.40, 0.80, 1.30], deaths=[0, 0, 0, 60])  # 6% in week 4
    status = words.status(analyse_flock(flock))
    assert status.title == "Too many birds died this week."
    assert (status.tone, status.view) == (Tone.BAD, View.BIRDS)


def test_status_ignores_a_problem_that_has_passed(flock_factory):
    flock = flock_factory([0.15, 0.40, 0.80, 1.30], deaths=[30, 1, 1, 1])
    assert words.status(analyse_flock(flock)).tone is Tone.GOOD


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
    assert palette.FORECAST in chart  # week 1 raised a warning


def test_user_text_is_escaped():
    page = html.top_bar("<script>x</script> & sons", week=3)
    assert "<script>" not in page and "&lt;script&gt;" in page and "&amp; sons" in page


def test_the_bird_grows_with_the_flock():
    assert art.bird(7) != art.bird(28)
    scales = [art.growth_scale(day, 42) for day in (0, 21, 42, 60)]
    assert scales == sorted(scales) and scales[-1] == 1.0
