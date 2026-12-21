"""Analysis bundle, report, charts and an end-to-end smoke test of the Streamlit app."""

import pytest
from streamlit.testing.v1 import AppTest

from flocksense.analysis import analyse_flock
from flocksense.config import get_settings
from flocksense.dataset import load_dataset_dir
from flocksense.paths import repo_path
from flocksense.report import report_csv, report_pdf
from flocksense.ui.charts import growth_chart, mortality_chart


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


def test_charts_have_standard_actuals_and_forecast(analysis):
    names = [trace.name for trace in growth_chart(analysis).data]
    assert any(name.startswith("Breed standard") for name in names)
    assert "Weighed (used by forecast)" in names
    assert "Predicted sale weight" in names
    assert len(mortality_chart(analysis).data[0].x) == analysis.flock.n_weeks


def test_app_runs_on_demo_data_and_shows_synthetic_banner():
    app = AppTest.from_file(str(repo_path("app.py")), default_timeout=60).run()
    assert not app.exception
    assert any("SYNTHETIC DATA" in w.value for w in app.warning)
    assert len(app.metric) == 4


def test_manual_entry_without_any_week_explains_instead_of_crashing():
    app = AppTest.from_file(str(repo_path("app.py")), default_timeout=60).run()
    app.radio[0].set_value("Enter records by hand").run()
    app.button[0].click().run()
    assert not app.exception
    assert any("at least one week" in e.value for e in app.error)
