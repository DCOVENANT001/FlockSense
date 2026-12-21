"""Input validation: bad data must produce clear, complete, human-readable errors."""

import pandas as pd
import pytest

from flocksense.dataset import dataset_from_frames
from flocksense.schemas import DataValidationError, validate_flocks_frame, validate_weekly_frame


def _flocks(**overrides) -> pd.DataFrame:
    row = {
        "flock_id": "F1",
        "farm_code": "FARM_X",
        "breed": "ross_308",
        "start_date": "2025-01-06",
        "chicks_placed": "100",
        "target_sale_age_days": "42",
        "is_synthetic": "true",
    }
    row.update(overrides)
    return pd.DataFrame([row])


def _weekly(rows: list[dict]) -> pd.DataFrame:
    base = {"flock_id": "F1", "avg_weight_kg": None, "feed_kg": "10", "deaths": "0", "notes": None}
    return pd.DataFrame([{**base, **r} for r in rows])


def test_valid_input_is_parsed_with_clean_types():
    flocks = validate_flocks_frame(_flocks())
    assert flocks.loc[0, "chicks_placed"] == 100
    assert flocks.loc[0, "is_synthetic"]
    weekly = validate_weekly_frame(
        _weekly([{"week": "1", "avg_weight_kg": "0.2"}, {"week": "2"}]), flocks
    )
    assert weekly["avg_weight_kg"].isna().tolist() == [False, True]


def test_target_sale_age_defaults_to_42_when_blank():
    flocks = validate_flocks_frame(_flocks(target_sale_age_days=None))
    assert flocks.loc[0, "target_sale_age_days"] == 42


@pytest.mark.parametrize(
    ("column", "value", "expected_phrase"),
    [
        ("chicks_placed", "-5", "must be more than 0"),
        ("chicks_placed", "12.5", "whole number"),
        ("breed", "broiler", "must be one of"),
        ("start_date", "next monday", "date written like"),
        ("is_synthetic", "maybe", "true or false"),
    ],
)
def test_bad_flock_values_give_friendly_messages(column, value, expected_phrase):
    with pytest.raises(DataValidationError) as info:
        validate_flocks_frame(_flocks(**{column: value}))
    message = str(info.value)
    assert "Row 2" in message
    assert column in message
    assert expected_phrase in message


def test_all_row_errors_are_reported_together():
    flocks = validate_flocks_frame(_flocks())
    bad = _weekly([{"week": "1", "deaths": "-1"}, {"week": "2", "feed_kg": "lots"}])
    with pytest.raises(DataValidationError) as info:
        validate_weekly_frame(bad, flocks)
    assert len(info.value.errors) == 2


def test_missing_column_is_reported():
    with pytest.raises(DataValidationError, match="Missing column"):
        validate_flocks_frame(_flocks().drop(columns="breed"))


def test_skipped_week_is_rejected_with_advice():
    flocks = validate_flocks_frame(_flocks())
    with pytest.raises(DataValidationError, match="missing week"):
        validate_weekly_frame(_weekly([{"week": "1"}, {"week": "3"}]), flocks)


def test_duplicate_week_unknown_flock_and_excess_deaths_are_rejected():
    flocks = validate_flocks_frame(_flocks())
    rows = [
        {"week": "1", "deaths": "60"},
        {"week": "1", "deaths": "60"},
        {"flock_id": "GHOST", "week": "1"},
    ]
    with pytest.raises(DataValidationError) as info:
        validate_weekly_frame(_weekly(rows), flocks)
    text = str(info.value)
    assert "more than one row for week 1" in text
    assert "not in the flocks table" in text
    assert "only 100 chicks were placed" in text


def test_duplicate_flock_ids_are_rejected():
    with pytest.raises(DataValidationError, match="appears more than once"):
        validate_flocks_frame(pd.concat([_flocks(), _flocks()]))


def test_dataset_exposes_flock_with_age_days():
    flocks = _flocks()
    weekly = _weekly([{"week": "1", "avg_weight_kg": "0.2"}, {"week": "2"}])
    flock = dataset_from_frames(flocks, weekly).flock("F1")
    assert flock.weekly["age_days"].tolist() == [7, 14]
    assert flock.up_to_week(1).n_weeks == 1
    assert len(flock.weighed) == 1
