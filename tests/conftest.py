"""Shared test helpers."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd
import pytest

from flocksense.dataset import FlockData
from flocksense.schemas import Breed


def make_flock(
    weights: Sequence[float | None],
    *,
    deaths: Sequence[int] | None = None,
    feed: Sequence[float] | None = None,
    chicks_placed: int = 1000,
    breed: Breed = Breed.ROSS_308,
    target_sale_age_days: int = 42,
) -> FlockData:
    """Build a ``FlockData`` with one weekly row per entry in ``weights`` (None = not weighed)."""
    n = len(weights)
    weekly = pd.DataFrame(
        {
            "flock_id": "TEST",
            "week": np.arange(1, n + 1),
            "avg_weight_kg": [np.nan if w is None else w for w in weights],
            "feed_kg": list(feed) if feed is not None else [100.0 * (i + 1) for i in range(n)],
            "deaths": list(deaths) if deaths is not None else [0] * n,
            "notes": None,
        }
    )
    weekly["avg_weight_kg"] = weekly["avg_weight_kg"].astype(float)
    weekly["age_days"] = weekly["week"] * 7
    return FlockData(
        flock_id="TEST",
        farm_code="TEST_FARM",
        breed=breed,
        start_date=pd.Timestamp("2025-01-06"),
        chicks_placed=chicks_placed,
        target_sale_age_days=target_sale_age_days,
        is_synthetic=True,
        weekly=weekly,
    )


@pytest.fixture
def flock_factory():
    return make_flock
