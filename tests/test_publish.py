"""Privacy: only agreed flocks and agreed columns can reach ``data/public/``."""

import pandas as pd
import pytest

from flocksense.config import get_settings
from flocksense.dataset import load_dataset_dir
from flocksense.paths import repo_path
from flocksense.publish import (
    PUBLIC_FLOCK_COLUMNS,
    PUBLIC_WEEKLY_COLUMNS,
    UNCONFIRMED_DATE_NOTE,
    public_tables,
)

FLOCKS = pd.DataFrame(
    {
        "flock_id": ["YES", "NO"],
        "start_date_confirmed": ["false", "true"],
        "data_notes": ["private words", "private words"],
        "phone": ["123", "456"],
    }
)
WEEKLY = pd.DataFrame(
    {"flock_id": ["YES", "NO"], "week": ["1", "1"], "notes": ["private words", "private words"]}
)


def test_only_agreed_flocks_and_columns_are_published():
    flocks, weekly = public_tables(FLOCKS, WEEKLY, ["YES"])
    assert list(flocks["flock_id"]) == list(weekly["flock_id"]) == ["YES"]
    assert list(flocks.columns) == [*PUBLIC_FLOCK_COLUMNS, "data_notes"]
    assert list(weekly.columns) == list(PUBLIC_WEEKLY_COLUMNS)
    assert list(flocks["data_notes"]) == [UNCONFIRMED_DATE_NOTE]
    assert "private" not in flocks.to_csv() + weekly.to_csv()


def test_a_misspelt_flock_is_an_error():
    with pytest.raises(ValueError, match="TYPO"):
        public_tables(FLOCKS, WEEKLY, ["TYPO"])


def test_committed_public_files_hold_nothing_extra():
    settings = get_settings()
    folder = repo_path(settings.paths.public_dir)
    flocks = pd.read_csv(folder / "flocks.csv", keep_default_na=False)
    weekly = pd.read_csv(folder / "weekly_records.csv")
    assert set(flocks["flock_id"]) == set(settings.privacy.public_flocks)
    assert set(weekly["flock_id"]) <= set(settings.privacy.public_flocks)
    assert set(flocks.columns) == {*PUBLIC_FLOCK_COLUMNS, "data_notes"}
    assert set(weekly.columns) == set(PUBLIC_WEEKLY_COLUMNS)
    assert set(flocks["data_notes"]) <= {UNCONFIRMED_DATE_NOTE, ""}
    assert not any(flock.is_synthetic for flock in load_dataset_dir(folder))
