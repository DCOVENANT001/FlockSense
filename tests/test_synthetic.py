"""Synthetic generator: reproducible, valid against the data contract, and labelled."""

import pandas as pd

from flocksense.config import get_settings
from flocksense.dataset import dataset_from_frames, load_dataset_dir
from flocksense.paths import repo_path
from flocksense.standards import load_standards
from flocksense.synthetic import SYNTHETIC_PREFIX, generate_synthetic


def _generate(seed: int | None = None, n_flocks: int = 10):
    cfg = get_settings().synthetic
    overrides = {"n_flocks": n_flocks} | ({"random_seed": seed} if seed is not None else {})
    return generate_synthetic(cfg.model_copy(update=overrides), load_standards())


def test_same_seed_gives_identical_data():
    a_flocks, a_weekly = _generate()
    b_flocks, b_weekly = _generate()
    pd.testing.assert_frame_equal(a_flocks, b_flocks)
    pd.testing.assert_frame_equal(a_weekly, b_weekly)


def test_different_seed_gives_different_data():
    _, a = _generate(seed=1)
    _, b = _generate(seed=2)
    assert not a["feed_kg"].equals(b["feed_kg"])


def test_generated_data_passes_validation_and_is_labelled():
    flocks, weekly = _generate()
    dataset = dataset_from_frames(flocks.astype(str), weekly)
    assert dataset.flocks["is_synthetic"].all()
    assert dataset.flocks["flock_id"].str.startswith(SYNTHETIC_PREFIX).all()
    assert dataset.flocks["farm_code"].str.startswith(SYNTHETIC_PREFIX).all()


def test_sale_week_is_always_weighed_and_some_weeks_are_missing():
    flocks, weekly = _generate(n_flocks=30)
    last_weeks = weekly.groupby("flock_id")["week"].transform("max") == weekly["week"]
    assert weekly.loc[last_weeks, "avg_weight_kg"].notna().all()
    assert weekly["avg_weight_kg"].isna().any()


def test_committed_synthetic_files_are_labelled_and_valid():
    folder = repo_path(get_settings().paths.synthetic_dir)
    dataset = load_dataset_dir(folder, prefix="synthetic_")
    assert len(dataset) == get_settings().synthetic.n_flocks
    assert dataset.flocks["is_synthetic"].all()
