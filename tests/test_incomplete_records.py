"""Real records have gaps: unrecorded deaths, bag-count feed, an unconfirmed start date.

All numbers here are made up. Real farm records never appear in tests.
"""

import io

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from flocksense.analysis import analyse_flock
from flocksense.config import get_settings
from flocksense.dataset import load_dataset
from flocksense.paths import repo_path
from flocksense.report import report_csv, report_pdf
from flocksense.schemas import Breed, DataValidationError
from flocksense.ui import data_sources, html, lineup, palette, svg, words

FLOCKS = (
    "flock_id,farm_code,breed,start_date,chicks_placed,is_synthetic,"
    "farm_name,location,start_date_confirmed,data_notes\n"
    "F1,FARM_T,,2025-01-06,200,false,Test Farm,Testland,false,The book shows two dates.\n"
)
HEADER = (
    "flock_id,week,avg_weight_kg,min_weight_kg,max_weight_kg,deaths,cum_feed_bags,feed_kg,notes\n"
)
WEEKLY = (
    HEADER + "F1,1,,,,10,,,\nF1,2,0.40,0.30,0.50,4,,,\nF1,3,0.80,0.50,1.10,,8,,Vaccine on day 15\n"
)


def load(weekly: str = WEEKLY, flocks: str = FLOCKS):
    return load_dataset(io.StringIO(flocks), io.StringIO(weekly))


@pytest.fixture
def analysis():
    return analyse_flock(load().flock("F1"))


# --- Contract ---------------------------------------------------------------


def test_blank_breed_means_unknown_and_farm_details_are_kept():
    flock = load().flock("F1")
    assert flock.breed is Breed.UNKNOWN
    assert (flock.farm_name, flock.location) == ("Test Farm", "Testland")


def test_unconfirmed_start_date_must_be_explained():
    assert load().flock("F1").start_date_confirmed is False
    with pytest.raises(DataValidationError, match="unconfirmed start date"):
        load(flocks=FLOCKS.replace("The book shows two dates.", ""))


@pytest.mark.parametrize(
    ("row", "message"),
    [
        ("F1,4,0.9,1.0,1.2,0,9,,\n", "lowest, average, highest"),
        ("F1,4,,,,0,7,,\n", "goes down"),
        ("F1,4,,,,0,,50,\n", "Use only one"),
    ],
)
def test_contradictory_records_are_rejected(row, message):
    with pytest.raises(DataValidationError, match=message):
        load(WEEKLY + row)


# --- Metrics ----------------------------------------------------------------


def test_unrecorded_deaths_stay_missing_and_are_never_zero(analysis):
    week3 = analysis.metrics.iloc[2]
    assert pd.isna(week3["deaths"]) and pd.isna(week3["weekly_mortality_pct"])
    assert analysis.weeks_without_deaths == [3]
    assert week3["birds_alive"] == 200 - 14  # known deaths only
    assert week3["livability_pct"] == pytest.approx(93.0)
    assert all(alert.week != 3 for alert in analysis.alerts)


def test_a_gap_in_deaths_blanks_every_later_metric_that_needs_them():
    weekly = HEADER + "F1,1,0.15,,,0,,30,\nF1,2,0.40,,,,,60,\nF1,3,0.80,,,1,,90,\n"
    metrics = analyse_flock(load(weekly).flock("F1")).metrics
    assert metrics["fcr"].notna().tolist() == [True, False, False]


def test_a_gap_in_weekly_feed_is_not_treated_as_zero():
    weekly = HEADER + "F1,1,0.15,,,0,,30,\nF1,2,0.40,,,0,,,\nF1,3,0.80,,,1,,90,\n"
    metrics = analyse_flock(load(weekly).flock("F1")).metrics
    assert metrics["cum_feed_kg"].notna().tolist() == [True, False, False]


# --- Estimates --------------------------------------------------------------


def test_cumulative_bags_are_not_split_into_weeks(analysis):
    assert analysis.metrics["feed_kg"].isna().all()
    assert analysis.metrics["fcr"].isna().all()  # an estimate never poses as a measurement


def test_feed_estimate_formula(analysis):
    estimate = analysis.feed_estimate
    assert estimate.gain_kg == pytest.approx(186 * 0.80 - 200 * 0.040)
    assert estimate.fcr == pytest.approx(8 * 25 / (186 * 0.80 - 200 * 0.040))


def test_bag_size_is_a_setting():
    settings = get_settings()
    half = settings.assumptions.model_copy(update={"feed_bag_kg": 12.5})
    flock = load().flock("F1")
    full_fcr = analyse_flock(flock).feed_estimate.fcr
    half_bag = analyse_flock(flock, settings=settings.model_copy(update={"assumptions": half}))
    assert half_bag.feed_estimate.fcr == pytest.approx(full_fcr / 2)


def test_weight_spread(analysis):
    latest = analysis.weight_spreads[-1]
    assert latest.spread_kg == pytest.approx(0.60)
    assert latest.pct_of_avg == pytest.approx(75.0)


# --- Forecast ---------------------------------------------------------------


def test_unknown_breed_with_two_weighings_gets_no_forecast(analysis):
    assert analysis.prediction is None
    assert "at least 3" in analysis.no_forecast_reason


def test_appending_one_line_adds_a_week():
    appended = analyse_flock(load(WEEKLY + "F1,4,1.30,0.90,1.70,2,12,,\n").flock("F1"))
    assert appended.summary["week"] == 4
    assert appended.feed_estimate.bags == 12
    assert appended.prediction is not None  # three weighings are enough for the growth curve
    assert appended.weeks_without_deaths == [3]


# --- What people see --------------------------------------------------------


def test_words_say_what_is_missing_and_assumed(analysis):
    assert words.farm_title(analysis) == "Test Farm"
    assert words.warning(analysis) is None  # a gap is a note, not an alarm
    assert "Week 3 not counted" in words.birds_tile(analysis)[1]
    assert words.birds_row(analysis)[1].endswith("or more died")
    text = " ".join(words.assumptions(analysis))
    for expected in ("not confirmed", "Week 3 deaths were not recorded", "25 kg", "40 g", "day 42"):
        assert expected in text


def test_charts_draw_the_gap_as_unknown_and_no_forecast(analysis):
    assert ">?</text>" in svg.deaths_chart(analysis)
    assert palette.FORECAST not in svg.weight_chart(analysis)


def test_growth_bars_leave_unweighed_weeks_empty(analysis):
    bars = html.growth_bars(lineup.build(analysis))
    assert bars.count('class="mine" style') == 2  # only the two real weigh-ins
    assert "not weighed" in bars and "Expected" not in bars


def test_week_table_names_every_gap(analysis):
    first, _, third = words.week_rows(analysis)
    assert first.weight == "" and third.died == ""
    assert not first.alive.endswith("or fewer") and third.alive.endswith("or fewer")
    assert third.feed.endswith("bags")
    assert words.feed_heading(analysis) == "Feed so far"
    table = html.week_table([first, third], "Feed so far")
    assert table.count("not recorded") == sum(
        not v for r in (first, third) for v in (r.weight, r.feed, r.died, r.alive)
    )


def test_lineup_never_invents_a_weight(analysis):
    steps = lineup.build(analysis)
    assert steps[0].weight == ""  # week 1 was not weighed
    assert steps[-1].weight == "?"  # no forecast yet


def test_reports_label_estimates_and_gaps(analysis):
    text = report_csv(analysis).decode()
    assert "FCR (estimate)" in text and "reference only, breed not confirmed" in text
    assert "Need more weeks of data" in text and "SYNTHETIC" not in text
    assert report_pdf(analysis).startswith(b"%PDF")


@pytest.mark.parametrize(
    ("view", "expected"),
    [
        ("home", "Week 3 not counted"),
        ("weight", "Need more weeks of data"),
        ("weight", "Reference only, breed not confirmed"),
        ("birds", "not recorded"),
        ("feed", "Estimate, if one bag is 25 kg"),
    ],
)
def test_every_screen_works_with_gaps(monkeypatch, view, expected):
    monkeypatch.setattr(data_sources, "demo_dataset", load)
    monkeypatch.setattr(data_sources, "available_sources", lambda: [data_sources.DEMO])
    app = AppTest.from_file(str(repo_path("app.py")), default_timeout=60)
    app.query_params["view"] = view
    app.run()
    assert not app.exception
    page = " ".join(str(el.proto) for el in app.get("html"))
    assert expected in page
    assert ("What we assumed" in page) is (view != "home")  # one tap away, never lost
    assert "synthetic" not in page


def test_hand_entry_with_a_blank_cell_is_analysed(monkeypatch):
    def filled_in(blank, **_):
        return blank.head(2).assign(feed_kg=[60.0, 120.0], deaths=[3, None])

    monkeypatch.setattr(data_sources.st, "data_editor", filled_in)
    app = AppTest.from_file(str(repo_path("app.py")), default_timeout=60).run()
    app.radio(key="source").set_value(data_sources.MANUAL).run()
    app.text_input[0].set_value("Hill <b>Farm</b>")
    next(b for b in app.button if b.label == "Show my birds").click().run()
    assert not app.exception
    assert "Hill &lt;b&gt;Farm" in " ".join(str(el.proto) for el in app.get("html"))
    assert "Week 2 not counted" in " ".join(str(el.proto) for el in app.get("html"))
