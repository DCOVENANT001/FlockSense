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


PRACTICE_SOURCES = [data_sources.DEMO, data_sources.UPLOAD, data_sources.MANUAL]
HOME = 'class=\\"fs-hero'  # the big panel, which only home has (as escaped in the proto)


def _html(app: AppTest) -> str:
    return " ".join(str(el.proto) for el in app.get("html"))


@pytest.fixture
def app(monkeypatch):
    """The app on practice flocks, even on a computer that has real farm data."""
    monkeypatch.setattr(data_sources, "available_sources", lambda: PRACTICE_SOURCES)
    return AppTest.from_file(str(repo_path("app.py")), default_timeout=60).run()


def test_home_is_led_by_growth_then_three_tiles(app):
    assert not app.exception
    page = _html(app)
    assert "Practice flock" in page  # never mistaken for a real farm
    assert page.count(HOME) == 1
    assert page.count('class=\\"fs-tile') == 3
    for part in ("How they are growing", "Week by week"):  # in the open, not folded away
        assert part in page
    assert not any("Settings" in e.label for e in app.expander)
    assert page.index(HOME) < page.index('class=\\"fs-tile')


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


def test_chosen_flock_is_kept_when_moving_between_screens(app):
    next(s for s in app.selectbox if s.label == "Which flock?").set_value("SYN_F002").run()
    home = _html(app)
    app.button(key="tap_birds").click().run()
    app.button(key="back").click().run()
    assert _html(app) == home


def test_unknown_view_falls_back_to_home():
    app = AppTest.from_file(str(repo_path("app.py")), default_timeout=60)
    app.query_params["view"] = "nonsense"
    app.run()
    assert not app.exception
    assert HOME in _html(app)


def test_flock_menu_uses_friendly_names_not_ids(app):
    menu = next(s for s in app.selectbox if s.label == "Which flock?")
    assert menu.options[0] == "Practice flock 1"
    assert "synthetic" in " ".join(c.value for c in app.caption)
    before = _html(app)
    menu.set_value("SYN_F002").run()
    assert not app.exception
    assert _html(app) != before


def test_practice_is_offered_only_without_real_farm_data(monkeypatch, tmp_path):
    monkeypatch.setattr(data_sources, "repo_path", lambda _: tmp_path)
    assert data_sources.available_sources()[0] == data_sources.DEMO
    (tmp_path / "flocks.csv").touch()
    sources = data_sources.available_sources()
    assert sources[0] == data_sources.REAL and data_sources.DEMO not in sources


def test_private_records_come_before_published_ones(monkeypatch, tmp_path):
    monkeypatch.setattr(data_sources, "repo_path", lambda folder: tmp_path / folder)
    paths = get_settings().paths
    for folder in (paths.public_dir, paths.real_dir):  # published first, then private appears
        (tmp_path / folder).mkdir(parents=True)
        (tmp_path / folder / "flocks.csv").touch()
        assert data_sources.real_data_dir() == tmp_path / folder


def test_the_online_app_opens_on_the_published_farm(monkeypatch):
    public = repo_path(get_settings().paths.public_dir)
    monkeypatch.setattr(data_sources, "real_data_dir", lambda: public)
    app = AppTest.from_file(str(repo_path("app.py")), default_timeout=60).run()
    assert not app.exception
    assert "Practice flock" not in _html(app)
    assert app.radio(key="source").value == data_sources.REAL


def test_visitors_see_what_this_is_and_who_built_it(app):
    page = _html(app)
    assert "predicts broiler growth for small farms" in page
    assert "Built by Covenant Ademola" in page and "linkedin.com/in/" in page


def test_manual_entry_without_any_week_explains_instead_of_crashing(app):
    app.radio(key="source").set_value(data_sources.MANUAL).run()
    next(b for b in app.button if b.label == "Show my birds").click().run()
    assert not app.exception
    assert any("at least one week" in e.value for e in app.error)
