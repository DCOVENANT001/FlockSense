"""Turn private farm records into the small public tables behind the online app.

Privacy by allow-list: a flock is published only if it is named in
``config.yaml`` (its farmer agreed), and only the columns listed here are copied.
Notes are never copied, because free text can hold anything.
"""

from __future__ import annotations

from collections.abc import Collection

import pandas as pd

PUBLIC_FLOCK_COLUMNS: tuple[str, ...] = (
    "flock_id",
    "farm_code",
    "farm_name",
    "location",
    "breed",
    "start_date",
    "start_date_confirmed",
    "chicks_placed",
    "target_sale_age_days",
    "is_synthetic",
)
PUBLIC_WEEKLY_COLUMNS: tuple[str, ...] = (
    "flock_id",
    "week",
    "avg_weight_kg",
    "min_weight_kg",
    "max_weight_kg",
    "deaths",
    "cum_feed_bags",
    "feed_kg",
)
UNCONFIRMED_DATE_NOTE = "The farmer has not confirmed the start date."


def public_tables(
    flocks: pd.DataFrame, weekly: pd.DataFrame, agreed: Collection[str]
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The publishable part of raw (text) ``flocks`` and ``weekly`` tables.

    Raises ``ValueError`` if an agreed flock is missing from the records.
    """
    missing = set(agreed) - set(flocks["flock_id"])
    if missing:
        raise ValueError(f"No records found for: {', '.join(sorted(missing))}")
    public_flocks = flocks[flocks["flock_id"].isin(agreed)].reindex(
        columns=list(PUBLIC_FLOCK_COLUMNS)
    )
    unconfirmed = public_flocks["start_date_confirmed"].astype(str).str.lower() == "false"
    # The schema asks for a note when the date is in doubt; use a fixed sentence, not theirs.
    public_flocks["data_notes"] = unconfirmed.map({True: UNCONFIRMED_DATE_NOTE, False: ""})
    public_weekly = weekly[weekly["flock_id"].isin(agreed)].reindex(
        columns=list(PUBLIC_WEEKLY_COLUMNS)
    )
    return public_flocks, public_weekly
