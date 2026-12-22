"""Loading validated data into convenient objects.

``Dataset`` holds the two validated tables; ``FlockData`` is one flock (its
metadata plus its weekly records), which is what the metrics, prediction and
alert modules work on.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import IO

import pandas as pd

from flocksense.schemas import (
    DAYS_PER_WEEK,
    Breed,
    validate_flocks_frame,
    validate_weekly_frame,
)


@dataclass(frozen=True)
class FlockData:
    """One flock: metadata and its weekly records (sorted by week).

    ``weekly`` has the ``weekly_records.csv`` columns plus ``age_days``
    (= week x 7, the bird age at the end of that week).
    """

    flock_id: str
    farm_code: str
    breed: Breed
    start_date: pd.Timestamp
    chicks_placed: int
    target_sale_age_days: int
    is_synthetic: bool
    weekly: pd.DataFrame
    farm_name: str | None = None
    location: str | None = None
    start_date_confirmed: bool = True
    data_notes: str | None = None

    @property
    def n_weeks(self) -> int:
        return len(self.weekly)

    @property
    def weighed(self) -> pd.DataFrame:
        """Only the weeks in which the birds were weighed."""
        return self.weekly[self.weekly["avg_weight_kg"].notna()]

    def up_to_week(self, cutoff_week: int) -> FlockData:
        """Return a copy that only knows the records up to ``cutoff_week``.

        This is how the backtest hides the future from a forecast.
        """
        visible = self.weekly[self.weekly["week"] <= cutoff_week].reset_index(drop=True)
        return FlockData(**{**self.__dict__, "weekly": visible})


def _text_or_none(value: object) -> str | None:
    return None if value is None or pd.isna(value) else str(value)


@dataclass(frozen=True)
class Dataset:
    """Validated ``flocks`` and ``weekly`` tables."""

    flocks: pd.DataFrame
    weekly: pd.DataFrame

    @property
    def flock_ids(self) -> list[str]:
        return list(self.flocks["flock_id"])

    def flock(self, flock_id: str) -> FlockData:
        """Return one flock by ID. Raises ``KeyError`` if it does not exist."""
        rows = self.flocks[self.flocks["flock_id"] == flock_id]
        if rows.empty:
            raise KeyError(f"No flock with id '{flock_id}'")
        meta = rows.iloc[0]
        weekly = self.weekly[self.weekly["flock_id"] == flock_id].sort_values("week")
        weekly = weekly.reset_index(drop=True).assign(age_days=lambda d: d["week"] * DAYS_PER_WEEK)
        return FlockData(
            flock_id=str(meta["flock_id"]),
            farm_code=str(meta["farm_code"]),
            breed=Breed(meta["breed"]),
            start_date=pd.Timestamp(meta["start_date"]),
            chicks_placed=int(meta["chicks_placed"]),
            target_sale_age_days=int(meta["target_sale_age_days"]),
            is_synthetic=bool(meta["is_synthetic"]),
            weekly=weekly,
            farm_name=_text_or_none(meta.get("farm_name")),
            location=_text_or_none(meta.get("location")),
            start_date_confirmed=bool(meta.get("start_date_confirmed", True)),
            data_notes=_text_or_none(meta.get("data_notes")),
        )

    def __iter__(self) -> Iterator[FlockData]:
        return (self.flock(flock_id) for flock_id in self.flock_ids)

    def __len__(self) -> int:
        return len(self.flocks)


def read_raw_csv(source: str | Path | IO) -> pd.DataFrame:
    """Read a CSV as text, so pydantic (not pandas) decides how to parse each cell."""
    frame = pd.read_csv(source, dtype=str, keep_default_na=True, skipinitialspace=True)
    frame.columns = [str(c).strip() for c in frame.columns]
    return frame


def dataset_from_frames(flocks_raw: pd.DataFrame, weekly_raw: pd.DataFrame) -> Dataset:
    """Validate two raw tables and return a ``Dataset``.

    Raises:
        DataValidationError: if either table breaks the data contract.
    """
    flocks = validate_flocks_frame(flocks_raw)
    weekly = validate_weekly_frame(weekly_raw, flocks)
    return Dataset(flocks=flocks, weekly=weekly)


def load_dataset(flocks_csv: str | Path | IO, weekly_csv: str | Path | IO) -> Dataset:
    """Read and validate ``flocks.csv`` and ``weekly_records.csv``."""
    return dataset_from_frames(read_raw_csv(flocks_csv), read_raw_csv(weekly_csv))


def load_dataset_dir(directory: str | Path, prefix: str = "") -> Dataset:
    """Load ``<prefix>flocks.csv`` and ``<prefix>weekly_records.csv`` from a folder.

    Synthetic files use ``prefix="synthetic_"`` so the label is in the file name.
    """
    directory = Path(directory)
    return load_dataset(
        directory / f"{prefix}flocks.csv", directory / f"{prefix}weekly_records.csv"
    )
