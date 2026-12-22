"""Input data contracts and human-readable validation.

The CSVs may come from a farmer's upload, so every problem is reported in plain
English with the row number as it appears in a spreadsheet (the header is row 1),
and *all* problems are reported at once instead of stopping at the first one.

Two layers of checks:

1. **Row checks** (pydantic): types, ranges and allowed values in each row.
2. **Table checks**: rules that need several rows or columns, such as duplicate
   IDs, weeks that skip a number, or more deaths than chicks placed.

**A blank cell means "not recorded", never zero.** Real farm records have gaps;
they are kept as gaps so that later steps can say so instead of guessing.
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
    """One row of ``flocks.csv``: a batch of chicks placed together.

    ``breed`` may be blank, which means ``unknown``. A start date the farmer has
    not confirmed is marked with ``start_date_confirmed = false`` and must be
    explained in ``data_notes``. ``farm_name`` and ``location`` are shown on the
    dashboard, so fill them in only with the farmer's agreement.
    """

    flock_id: str = Field(min_length=1)
    farm_code: str = Field(min_length=1)
    breed: Breed = Breed.UNKNOWN
    start_date: date
    chicks_placed: int = Field(gt=0)
    target_sale_age_days: int = Field(default=42, gt=0, le=120)
    is_synthetic: bool
    farm_name: str | None = None
    location: str | None = None
    start_date_confirmed: bool = True
    data_notes: str | None = None


class WeeklyRecord(_Row):
    """One row of ``weekly_records.csv``: what the farmer recorded for one week.

    Every measurement is optional; blank means "not recorded". The upper bound
    of 10 kg is a sanity check against typing errors (for example grams typed
    into a kilogram column), not a biological claim.

    Feed is recorded in **one** of two ways per flock:

    - ``feed_kg``: feed used that week by the whole flock;
    - ``cum_feed_bags``: bags eaten **in total since day 0**, up to the end of
      that week. For farmers who only count bags; it is never split into weeks.
    """

    flock_id: str = Field(min_length=1)
    week: int = Field(ge=1, le=20)
    avg_weight_kg: float | None = Field(default=None, gt=0, le=10)
    feed_kg: float | None = Field(default=None, ge=0)
    deaths: int | None = Field(default=None, ge=0)
    notes: str | None = None
    max_weight_kg: float | None = Field(default=None, gt=0, le=10)
    min_weight_kg: float | None = Field(default=None, gt=0, le=10)
    cum_feed_bags: float | None = Field(default=None, ge=0)


FLOCK_COLUMNS: tuple[str, ...] = tuple(FlockRecord.model_fields)
WEEKLY_COLUMNS: tuple[str, ...] = tuple(WeeklyRecord.model_fields)
# Columns a file may leave out entirely, so older files keep working.
_OPTIONAL_COLUMNS = {
    "target_sale_age_days",
    "farm_name",
    "location",
    "start_date_confirmed",
    "data_notes",
    "avg_weight_kg",
    "notes",
    "max_weight_kg",
    "min_weight_kg",
    "cum_feed_bags",
}
_WEEKLY_FLOATS = ["avg_weight_kg", "feed_kg", "max_weight_kg", "min_weight_kg", "cum_feed_bags"]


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
        errors.extend(
            f"Flock '{r.flock_id}' has an unconfirmed start date; say why in 'data_notes'."
            for r in records
            if not r.start_date_confirmed and not r.data_notes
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
    - weeks run 1, 2, 3, ... without gaps (a blank *cell* is fine and means "not
      recorded"; a missing *week* is not, because then nobody knows it is missing);
    - total recorded deaths never exceed chicks placed;
    - lowest <= average <= highest weight;
    - a flock uses ``feed_kg`` or ``cum_feed_bags``, not both, and the bag total
      never goes down.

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
    out[_WEEKLY_FLOATS] = out[_WEEKLY_FLOATS].astype("float64")
    out["deaths"] = out["deaths"].astype("Int64")  # whole numbers that can be missing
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
                "for every week (leave a cell blank if it was not recorded)."
            )
        if flock_id in placed.index and group["deaths"].sum() > placed[flock_id]:
            errors.append(
                f"Flock '{flock_id}' records {int(group['deaths'].sum())} deaths but only "
                f"{int(placed[flock_id])} chicks were placed."
            )
        errors.extend(_weight_order_errors(flock_id, group))
        errors.extend(_feed_errors(flock_id, group.sort_values("week")))
    return errors


def _weight_order_errors(flock_id: str, group: pd.DataFrame) -> list[str]:
    """Lowest <= average <= highest, for whichever of the three were recorded."""
    low, avg, high = (group[f"{k}_weight_kg"] for k in ("min", "avg", "max"))
    wrong = group.loc[(low > avg) | (avg > high) | (low > high), "week"]
    return [
        f"Flock '{flock_id}', week {week}: the weights must go lowest, average, highest."
        for week in wrong
    ]


def _feed_errors(flock_id: str, group: pd.DataFrame) -> list[str]:
    errors = []
    bags = group["cum_feed_bags"].dropna()
    if len(bags) and group["feed_kg"].notna().any():
        errors.append(
            f"Flock '{flock_id}' uses both 'feed_kg' and 'cum_feed_bags'. Use only one, so the "
            "same feed is not counted twice."
        )
    if (bags.diff() < 0).any():
        errors.append(
            f"Flock '{flock_id}': 'cum_feed_bags' goes down. It must be the total since day 0, "
            "not the bags used that week."
        )
    return errors
