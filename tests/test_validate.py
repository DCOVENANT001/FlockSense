"""Backtest: correct bookkeeping, no leakage, and saved outputs."""

import numpy as np
import pandas as pd
import pytest

from flocksense.backtest_outputs import save_backtest_outputs, summary_to_markdown
from flocksense.config import get_settings
from flocksense.dataset import dataset_from_frames
from flocksense.predict import ResidualCalibration
from flocksense.standards import load_standards
from flocksense.synthetic import generate_synthetic
from flocksense.validate import actual_sale_weight, run_backtest

SETTINGS = get_settings()


@pytest.fixture(scope="module")
def small_dataset():
    cfg = SETTINGS.synthetic.model_copy(update={"n_flocks": 8, "random_seed": 7})
    flocks, weekly = generate_synthetic(cfg, load_standards())
    return dataset_from_frames(flocks.astype(str), weekly)


@pytest.fixture(scope="module")
def result(small_dataset):
    return run_backtest(small_dataset, SETTINGS)


def test_one_row_per_flock_method_and_cutoff(result):
    n_cutoffs = len(SETTINGS.backtest.cutoff_weeks)
    assert len(result.predictions) == 8 * 2 * n_cutoffs
    assert set(result.summary["n_flocks"]) == {8}


def test_metrics_are_computed_correctly(result):
    rows = result.predictions
    part = rows[(rows["method"] == "curve_scaling") & (rows["cutoff_week"] == 3)]
    summary = result.summary.set_index(["method", "cutoff_week"]).loc[("curve_scaling", 3)]
    assert summary["mae_kg"] == pytest.approx(
        np.mean(np.abs(part["predicted_kg"] - part["actual_kg"]))
    )
    expected_mape = (
        np.mean(np.abs(part["predicted_kg"] - part["actual_kg"]) / part["actual_kg"]) * 100
    )
    assert summary["mape_pct"] == pytest.approx(expected_mape)
    assert 0 <= summary["coverage_90_pct"] <= 100


def test_all_synthetic_results_are_labelled_synthetic(result):
    assert set(result.predictions["data_source"]) == {"synthetic"}
    assert result.calibration.data_source == "synthetic"


def test_flocks_without_sale_weight_are_skipped(small_dataset):
    weekly = small_dataset.weekly.copy()
    first = small_dataset.flock_ids[0]
    weekly.loc[(weekly["flock_id"] == first) & (weekly["week"] == 6), "avg_weight_kg"] = np.nan
    dataset = type(small_dataset)(flocks=small_dataset.flocks, weekly=weekly)
    assert actual_sale_weight(dataset.flock(first)) is None
    result = run_backtest(dataset, SETTINGS)
    assert first in result.skipped
    assert first not in set(result.predictions["flock_id"])


def test_leave_one_out_removes_exactly_one_residual():
    calibration = ResidualCalibration("synthetic")
    for r in [0.1, 0.2, 0.3]:
        calibration.add("curve_scaling", 3, r)
    held_out = calibration.without("curve_scaling", 3, 1)
    assert held_out.get("curve_scaling", 3) == [0.1, 0.3]
    assert calibration.get("curve_scaling", 3) == [0.1, 0.2, 0.3]  # original untouched


def test_calibration_round_trips_through_json(tmp_path):
    calibration = ResidualCalibration("synthetic")
    calibration.add("curve_scaling", 2, -0.04)
    calibration.save(tmp_path / "residuals.json")
    loaded = ResidualCalibration.load(tmp_path / "residuals.json")
    assert loaded.get("curve_scaling", 2) == [-0.04]
    assert ResidualCalibration.load(tmp_path / "missing.json") is None


def test_outputs_are_written(result, tmp_path):
    paths = save_backtest_outputs(result, tmp_path)
    names = {p.name for p in paths}
    assert {"backtest_summary.csv", "backtest_summary.md", "backtest_mape_by_cutoff.png"} <= names
    assert all(p.stat().st_size > 0 for p in paths)


def test_empty_summary_renders_a_message():
    assert "No completed flocks" in summary_to_markdown(pd.DataFrame())
