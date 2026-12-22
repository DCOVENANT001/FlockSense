"""Plain-words text, the SVG charts and the HTML helpers (no Streamlit needed)."""

import re

import pandas as pd
import pytest

from flocksense.analysis import analyse_flock
from flocksense.predict import Method
from flocksense.ui import art, html, lineup, palette, svg, words
from flocksense.ui.words import Tone, View


@pytest.fixture
def healthy(flock_factory):
    return analyse_flock(flock_factory([0.20, 0.52, 1.00, 1.60]), method=Method.CURVE_SCALING)


@pytest.mark.parametrize(
    ("pct", "phrase", "tone"),
    [
        (107.4, "7% bigger", Tone.GOOD),
        (100.6, "On target", Tone.GOOD),
        (93.0, "7% smaller", Tone.WATCH),  # under target but above the 90% alert line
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


def test_growth_comes_with_the_gain_since_the_last_weighing(healthy):
    assert words.growth(healthy) == ("Each bird weighs", "1.60 kg", "Up 0.60 kg in one week")


def test_growth_says_when_the_last_weighing_is_old(flock_factory):
    lead, value, change = words.growth(analyse_flock(flock_factory([0.15, None, 0.80, None])))
    assert (lead, value) == ("Each bird weighed, in week 3", "0.80 kg")
    assert change == "Up 0.65 kg in 2 weeks"


def test_sale_tile_gives_the_expected_weight_then_ready(healthy, flock_factory):
    assert words.sale_tile(healthy) == (words.kg(healthy.prediction.point_kg), "each, in 14 days")
    finished = analyse_flock(flock_factory([0.18, 0.45, 0.90, 1.45, 2.05, 2.65]))
    assert words.sale_tile(finished) == ("Today", "They have reached selling age.")


def test_the_main_panel_compares_the_birds_with_the_breed_target(healthy, flock_factory):
    assert words.compared_with_target(healthy) == "On target for their age."
    small = analyse_flock(flock_factory([0.20, 0.40]))
    assert words.compared_with_target(small) == "25% smaller than the breed target."


def test_birds_tile_names_the_weeks_only_while_they_are_few(flock_factory):
    few = analyse_flock(flock_factory([None] * 3, deaths=[5, 0, 4]))
    assert words.birds_tile(few) == ("991", "9 died: 5 in week 1 and 4 in week 3.")
    many = analyse_flock(flock_factory([None] * 5, deaths=[2, 2, 2, 2, 2]))
    assert words.birds_tile(many) == ("990", "10 died.")


def test_warning_shows_the_latest_problem_and_links_to_its_page(flock_factory):
    flock = flock_factory([0.15, 0.40, 0.80, 1.30], deaths=[0, 0, 0, 60])  # 6% in week 4
    problem = words.warning(analyse_flock(flock))
    assert problem.title == "Too many birds died this week."
    assert (problem.tone, problem.view) == (Tone.BAD, View.BIRDS)


def test_no_warning_when_well_or_when_the_problem_has_passed(healthy, flock_factory):
    assert words.warning(healthy) is None
    flock = flock_factory([0.20, 0.52, 1.00, 1.60], deaths=[30, 1, 1, 1])
    assert words.warning(analyse_flock(flock)) is None


def test_lineup_runs_from_chick_to_selling_day(healthy):
    steps = lineup.build(healthy)
    assert [s.label for s in steps] == ["Wk 1", "Wk 2", "Wk 3", "Now", "Wk 5", "Sell"]
    assert [s.weight for s in steps[:4]] == ["0.20", "0.52", "1.00", "1.60"]
    assert steps[4].weight == ""  # a week to come has a shadow, never a number
    assert steps[5].weight == f"{healthy.prediction.point_kg:.2f}"
    assert [s.size for s in steps] == sorted(s.size for s in steps)


def test_growth_bars_show_recorded_and_expected_weights_against_normal(healthy):
    steps = lineup.build(healthy)
    bars = html.growth_bars(steps)
    assert bars.count('class="normal" style') == 6  # every week has its grey bar
    assert bars.count('class="mine" style') == 4 + 1  # four weigh-ins and selling day
    assert "Expected" in bars and "not weighed" not in bars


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
    page = html.top_bar("<script>x</script> & sons", week=3, subtitle="")
    assert "<script>" not in page and "&lt;script&gt;" in page and "&amp; sons" in page


def test_the_bird_changes_with_age_and_has_a_plain_shadow():
    assert art.bird(7) != art.bird(28)
    assert set(re.findall("#[0-9A-F]{6}", art.shadow(28))) == {"#06402A"}
