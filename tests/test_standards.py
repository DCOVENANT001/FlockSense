"""Breed standards: tables are monotonic, interpolation is safe, placeholders are flagged."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from flocksense.paths import repo_path
from flocksense.schemas import Breed
from flocksense.standards import (
    BreedStandard,
    BreedStandardError,
    average_standard,
    check_standard_table,
    expected_weight,
    get_standard,
    load_standard_file,
    pct_of_standard,
)

STANDARD_FILES = sorted(repo_path("data/breed_standards").glob("*.csv"))


def _standard(breed: Breed, weights: list[float], feed: list[float]) -> BreedStandard:
    table = pd.DataFrame(
        {
            "age_days": [0, 7, 14, 21],
            "body_weight_kg": weights,
            "cum_feed_kg_per_bird": feed,
            "source": "test fixture",
            "source_year": 2025,
        }
    )
    return BreedStandard(breed=breed, table=table, source="test", is_placeholder=False)


@pytest.mark.parametrize("path", STANDARD_FILES, ids=lambda p: p.name)
def test_committed_tables_are_monotonic(path: Path):
    table = check_standard_table(pd.read_csv(path), path.name)
    assert table["body_weight_kg"].diff().dropna().gt(0).all()
    assert table["cum_feed_kg_per_bird"].diff().dropna().ge(0).all()


def test_both_breeds_are_present():
    assert {p.stem for p in STANDARD_FILES} >= {"ross_308", "cobb_500"}


def test_the_committed_tables_are_official_and_cited():
    for breed, sale_weight_kg in (("ross_308", 2.998), ("cobb_500", 3.278)):  # as published, day 42
        standard = get_standard(breed)
        assert not standard.is_placeholder and "2022" in standard.source
        assert float(standard.weight_at(42)) == pytest.approx(sale_weight_kg)


def test_placeholder_tables_are_flagged():
    for path in STANDARD_FILES:
        standard = load_standard_file(path, Breed(path.stem))
        if standard.source.upper().startswith("PLACEHOLDER"):
            assert standard.is_placeholder


def test_non_monotonic_table_is_rejected():
    bad = pd.DataFrame(
        {
            "age_days": [0, 7, 14],
            "body_weight_kg": [0.04, 0.20, 0.18],  # weight goes down: transcription error
            "cum_feed_kg_per_bird": [0, 0.1, 0.3],
            "source": "x",
            "source_year": 2025,
        }
    )
    with pytest.raises(BreedStandardError, match="strictly increase"):
        check_standard_table(bad, "bad.csv")


def test_pchip_matches_table_points_and_stays_monotonic():
    standard = _standard(Breed.ROSS_308, [0.04, 0.2, 0.5, 0.9], [0, 0.15, 0.6, 1.3])
    assert standard.weight_at([0, 7, 14, 21]) == pytest.approx([0.04, 0.2, 0.5, 0.9])
    dense = standard.weight_at(np.linspace(0, 21, 211))
    assert np.all(np.diff(dense) > 0)  # PCHIP never overshoots into a dip


def test_refuses_to_extrapolate_beyond_table():
    standard = _standard(Breed.ROSS_308, [0.04, 0.2, 0.5, 0.9], [0, 0.15, 0.6, 1.3])
    with pytest.raises(ValueError, match="refusing to extrapolate"):
        standard.weight_at(30)


def test_unknown_breed_is_the_mean_of_available_standards():
    a = _standard(Breed.ROSS_308, [0.04, 0.2, 0.5, 0.9], [0, 0.1, 0.6, 1.2])
    b = _standard(Breed.COBB_500, [0.04, 0.4, 0.7, 1.1], [0, 0.3, 0.8, 1.6])
    mean = average_standard([a, b])
    assert mean.breed is Breed.UNKNOWN
    assert mean.is_averaged
    assert mean.weight_at(14) == pytest.approx(0.6)
    assert mean.cum_feed_at(21) == pytest.approx(1.4)


def test_standard_fcr_is_feed_over_weight():
    standard = _standard(Breed.ROSS_308, [0.04, 0.2, 0.5, 0.9], [0, 0.15, 0.6, 1.35])
    assert standard.fcr_at(21) == pytest.approx(1.35 / 0.9)


def test_pct_of_standard_only_on_weighed_weeks():
    standard = _standard(Breed.ROSS_308, [0.04, 0.2, 0.5, 0.9], [0, 0.15, 0.6, 1.3])
    metrics = pd.DataFrame({"age_days": [7, 14, 21], "avg_weight_kg": [0.18, np.nan, 0.99]})
    pct = pct_of_standard(metrics, standard)
    assert pct[0] == pytest.approx(90.0)
    assert np.isnan(pct[1])
    assert pct[2] == pytest.approx(110.0)


def test_default_loader_and_expected_weight():
    assert get_standard("unknown").is_averaged
    assert expected_weight("ross_308", 0) == pytest.approx(get_standard("ross_308").hatch_weight_kg)
