"""Analysis bundle, report, and end-to-end tests of the Streamlit app's screens."""

import pytest
from streamlit.testing.v1 import AppTest

from flocksense.analysis import analyse_flock
from flocksense.config import get_settings
from flocksense.dataset import load_dataset_dir
from flocksense.paths import repo_path
from flocksense.report import report_csv, report_pdf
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


def _html(app: AppTest) -> str:
    return " ".join(str(el.proto) for el in app.get("html"))


@pytest.fixture
def app():
    return AppTest.from_file(str(repo_path("app.py")), default_timeout=60).run()


def test_home_shows_cards_and_synthetic_label(app):
    assert not app.exception
    page = _html(app)
    assert "synthetic" in page.lower()
    for card in ("Weight on selling day", "Size compared with normal", "Birds", "Feed"):
        assert card in page


@pytest.mark.parametrize(
    ("card", "heading"),
    [
        (View.WEIGHT, "Each bird should weigh about"),
        (View.SIZE, "than normal for their age"),
        (View.BIRDS, "birds are alive"),
        (View.FEED, "kg of feed to grow 1 kg"),
    ],
)
def test_tapping_a_card_opens_its_explanation_and_back_returns(app, card, heading):
    app.button(key=f"tap_{card.value}").click().run()
    assert not app.exception
    assert app.query_params.get("view") == card.value
    assert heading in _html(app)
    app.button(key="back").click().run()
    assert "view" not in app.query_params
    assert "Tap any box" in _html(app)


def test_unknown_view_falls_back_to_home():
    app = AppTest.from_file(str(repo_path("app.py")), default_timeout=60)
    app.query_params["view"] = "nonsense"
    app.run()
    assert not app.exception
    assert "Tap any box" in _html(app)


def test_manual_entry_without_any_week_explains_instead_of_crashing(app):
    app.radio(key="source").set_value("Enter records by hand").run()
    app.button[0].click().run()
    assert not app.exception
    assert any("at least one week" in e.value for e in app.error)
