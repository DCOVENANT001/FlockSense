"""Analysis bundle, report, and end-to-end tests of the Streamlit app's screens."""

import pytest
from streamlit.testing.v1 import AppTest

from flocksense.analysis import analyse_flock
from flocksense.config import get_settings
from flocksense.dataset import load_dataset_dir
from flocksense.paths import repo_path
from flocksense.report import report_csv, report_pdf
from flocksense.ui import data_sources
from flocksense.ui.words import View


@pytest.fixture(scope="module")
def analysis():
    folder = repo_path(get_settings().paths.synthetic_dir)
    flock = next(iter(load_dataset_dir(folder, prefix="synthetic_")))
    return analyse_flock(flock, cutoff_week=3)


def test_analysis_bundle(analysis):
    assert "pct_of_standard" in analysis.metrics
    assert analysis.prediction.cutoff_week == 3
    assert analysis.summary["week"] == analysis.flock.n_weeks


def test_reports_are_labelled_synthetic(analysis):
    csv = report_csv(analysis).decode()
    assert "SYNTHETIC" in csv
    pdf = report_pdf(analysis)
    assert pdf.startswith(b"%PDF")


HOME = 'class=\\"fs-hero'  # the big panel, which only home has (as escaped in the proto)


def _html(app: AppTest) -> str:
    return " ".join(str(el.proto) for el in app.get("html"))


@pytest.fixture
def app(monkeypatch):
    """The app on practice flocks, even on a computer that has real farm data."""
    monkeypatch.setattr(data_sources, "default_source", lambda sources: data_sources.DEMO)
    return AppTest.from_file(str(repo_path("app.py")), default_timeout=60).run()


def test_home_is_one_message_and_three_numbers(app):
    assert not app.exception
    page = _html(app)
    assert "Practice flock" in page  # never mistaken for a real farm
    assert page.count(HOME) == 1
    assert page.count('class=\\"fs-row') == 3


@pytest.mark.parametrize(
    ("card", "heading"),
    [
        (View.WEIGHT, "On selling day"),
        (View.BIRDS, "Died each week"),
        (View.FEED, "Feed to grow 1 kg of bird"),
    ],
)
def test_tapping_a_card_opens_its_explanation_and_back_returns(app, card, heading):
    app.button(key=f"tap_{card.value}").click().run()
    assert not app.exception
    assert app.query_params.get("view") == card.value
    assert heading in _html(app) and HOME not in _html(app)
    app.button(key="back").click().run()
    assert "view" not in app.query_params
    assert HOME in _html(app)


def test_unknown_view_falls_back_to_home():
    app = AppTest.from_file(str(repo_path("app.py")), default_timeout=60)
    app.query_params["view"] = "nonsense"
    app.run()
    assert not app.exception
    assert HOME in _html(app)


def test_manual_entry_without_any_week_explains_instead_of_crashing(app):
    app.radio(key="source").set_value("Enter records by hand").run()
    next(b for b in app.button if b.label == "Analyse").click().run()
    assert not app.exception
    assert any("at least one week" in e.value for e in app.error)
