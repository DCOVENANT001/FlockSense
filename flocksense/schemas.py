"""Input data contracts and human-readable validation.

The CSVs may come from a farmer's upload, so every problem is reported in plain
English with the row number as it appears in a spreadsheet (the header is row 1),
and *all* problems are reported at once instead of stopping at the first one.

Two layers of checks:

1. **Row checks** (pydantic): types, ranges and allowed values in each row.
2. **Table checks**: rules that need several rows, such as duplicate IDs, weeks
   that skip a number, or more deaths than chicks placed.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date
from enum import StrEnum
from typing import Any

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field, ValidationError

DAYS_PER_WEEK = 7
MAX_ERRORS_SHOWN = 30


class Breed(StrEnum):
    """Broiler breeds with a breed standard, plus ``unknown``."""

    ROSS_308 = "ross_308"
    COBB_500 = "cobb_500"
    UNKNOWN = "unknown"


class _Row(BaseModel):
    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True, frozen=True)


class FlockRecord(_Row):
    """One row of ``flocks.csv``: a batch of chicks placed together."""

    flock_id: str = Field(min_length=1)
    farm_code: str = Field(min_length=1)
    breed: Breed
    start_date: date
    chicks_placed: int = Field(gt=0)
    target_sale_age_days: int = Field(default=42, gt=0, le=120)
    is_synthetic: bool


class WeeklyRecord(_Row):
    """One row of ``weekly_records.csv``: what the farmer recorded for one week.

    ``avg_weight_kg`` is optional because farmers often skip weighing. The
    upper bound of 10 kg is a sanity check against typing errors (for example
    grams typed into a kilogram column), not a biological claim.
    """

    flock_id: str = Field(min_length=1)
    week: int = Field(ge=1, le=20)
    avg_weight_kg: float | None = Field(default=None, gt=0, le=10)
    feed_kg: float = Field(ge=0)
    deaths: int = Field(ge=0)
    notes: str | None = None


FLOCK_COLUMNS: tuple[str, ...] = tuple(FlockRecord.model_fields)
WEEKLY_COLUMNS: tuple[str, ...] = tuple(WeeklyRecord.model_fields)
_OPTIONAL_COLUMNS = {"target_sale_age_days", "avg_weight_kg", "notes"}


class DataValidationError(ValueError):
    """Raised when uploaded data breaks the data contract.

    ``errors`` holds one plain-English sentence per problem.
    """

    def __init__(self, source: str, errors: list[str]) -> None:
        self.source = source
        self.errors = errors
        shown = errors[:MAX_ERRORS_SHOWN]
        more = len(errors) - len(shown)
        lines = [f"{source}: {len(errors)} problem(s) found."] + [f"  - {e}" for e in shown]
        if more:
            lines.append(f"  ... and {more} more.")
        super().__init__("\n".join(lines))


# --------------------------------------------------------------------------- #
# Turning pydantic errors into farmer-friendly sentences
# --------------------------------------------------------------------------- #


def _friendly(error: dict[str, Any]) -> str:
    """Translate one pydantic error into plain English."""
    kind = error["type"]
    ctx = error.get("ctx", {})
    messages = {
        "missing": "is empty, but it is required",
        "string_too_short": "is empty, but it is required",
        "greater_than": f"must be more than {ctx.get('gt')}",
        "greater_than_equal": f"must be {ctx.get('ge')} or more",
        "less_than_equal": f"must be {ctx.get('le')} or less",
        "int_parsing": "must be a whole number",
        "int_from_float": "must be a whole number",
        "float_parsing": "must be a number",
        "date_parsing": "must be a date written like 2025-03-01",
        "date_from_datetime_parsing": "must be a date written like 2025-03-01",
        "date_from_datetime_inexact": "must be a date without a time",
        "bool_parsing": "must be true or false",
        "enum": f"must be one of: {ctx.get('expected', '')}",
    }
    return messages.get(kind, error["msg"])


def _clean_value(value: Any) -> Any:
    """Treat blank cells (NaN or whitespace) as missing."""
    if value is None:
        return None
    if isinstance(value, float) and pd.isna(value):
        return None
    if isinstance(value, str) and not value.strip():
        return None
    return value


def _validate_rows(
    frame: pd.DataFrame, model: type[_Row], source: str
) -> tuple[list[_Row], list[str]]:
    """Validate each row of ``frame`` against ``model``; collect every error."""
    records: list[_Row] = []
    errors: list[str] = []
    for position, raw in enumerate(frame.to_dict(orient="records")):
        row_number = position + 2  # +1 for 0-based index, +1 for the header row
        values = {k: v for k, v in ((k, _clean_value(v)) for k, v in raw.items()) if v is not None}
        try:
            records.append(model.model_validate(values))
        except ValidationError as exc:
            for err in exc.errors():
                column = ".".join(str(part) for part in err["loc"])
                got = raw.get(column)
                got_text = "" if _clean_value(got) is None else f" (you entered {got!r})"
                errors.append(f"Row {row_number}, column '{column}' {_friendly(err)}{got_text}.")
    return records, errors


def _missing_columns(frame: pd.DataFrame, expected: Iterable[str]) -> list[str]:
    required = [c for c in expected if c not in _OPTIONAL_COLUMNS]
    return [c for c in required if c not in frame.columns]


# --------------------------------------------------------------------------- #
# Public validators
# --------------------------------------------------------------------------- #


def validate_flocks_frame(frame: pd.DataFrame, source: str = "flocks.csv") -> pd.DataFrame:
    """Validate a flocks table and return it with clean types.

    Raises:
        DataValidationError: listing every problem found.
    """
    missing = _missing_columns(frame, FLOCK_COLUMNS)
    if missing:
        raise DataValidationError(source, [f"Missing column(s): {', '.join(missing)}."])

    records, errors = _validate_rows(frame, FlockRecord, source)
    if not errors:
        ids = pd.Series([r.flock_id for r in records])
        for flock_id in ids[ids.duplicated()].unique():
            errors.append(
                f"flock_id '{flock_id}' appears more than once; each flock needs a unique ID."
            )
    if errors:
        raise DataValidationError(source, errors)

    out = pd.DataFrame([r.model_dump() for r in records], columns=list(FLOCK_COLUMNS))
    out["breed"] = out["breed"].map(lambda b: Breed(b).value)
    out["start_date"] = pd.to_datetime(out["start_date"])
    return out


def validate_weekly_frame(
    frame: pd.DataFrame,
    flocks: pd.DataFrame,
    source: str = "weekly_records.csv",
) -> pd.DataFrame:
    """Validate weekly records against an already-validated flocks table.

    Besides row checks, this enforces that:

    - every ``flock_id`` exists in the flocks table;
    - each (flock, week) appears once;
    - weeks run 1, 2, 3, ... without gaps (feed must be complete to compute
      cumulative feed and FCR; a missing *weight* is fine, a missing *week* is not);
    - total deaths never exceed chicks placed.

    Raises:
        DataValidationError: listing every problem found.
    """
    missing = _missing_columns(frame, WEEKLY_COLUMNS)
    if missing:
        raise DataValidationError(source, [f"Missing column(s): {', '.join(missing)}."])

    records, errors = _validate_rows(frame, WeeklyRecord, source)
    if errors:
        raise DataValidationError(source, errors)

    out = pd.DataFrame([r.model_dump() for r in records], columns=list(WEEKLY_COLUMNS))
    out["avg_weight_kg"] = out["avg_weight_kg"].astype("float64")
    errors.extend(_table_errors(out, flocks))
    if errors:
        raise DataValidationError(source, errors)
    return out.sort_values(["flock_id", "week"], ignore_index=True)


def _table_errors(weekly: pd.DataFrame, flocks: pd.DataFrame) -> list[str]:
    """Checks that need more than one row."""
    errors: list[str] = []
    known = set(flocks["flock_id"])
    for flock_id in sorted(set(weekly["flock_id"]) - known):
        errors.append(f"flock_id '{flock_id}' has weekly records but is not in the flocks table.")

    duplicated = weekly[weekly.duplicated(["flock_id", "week"], keep=False)]
    for (flock_id, week), _ in duplicated.groupby(["flock_id", "week"]):
        errors.append(f"Flock '{flock_id}' has more than one row for week {week}.")

    placed = flocks.set_index("flock_id")["chicks_placed"]
    for flock_id, group in weekly.groupby("flock_id"):
        weeks = sorted(group["week"].unique())
        expected = list(range(1, len(weeks) + 1))
        if weeks != expected:
            gaps = sorted(set(range(1, max(weeks) + 1)) - set(weeks))
            errors.append(
                f"Flock '{flock_id}' is missing week(s) {', '.join(map(str, gaps))}. Add a row "
                "for every week (leave the weight blank if the birds were not weighed)."
            )
        if flock_id in placed.index and group["deaths"].sum() > placed[flock_id]:
            errors.append(
                f"Flock '{flock_id}' records {int(group['deaths'].sum())} deaths but only "
                f"{int(placed[flock_id])} chicks were placed."
            )
    return errors
