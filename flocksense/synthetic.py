"""Reproducible SYNTHETIC flocks, for tests and the demo only.

Synthetic data is never evidence about real farms. Every flock it creates is
labelled: ``is_synthetic = true``, IDs start with ``SYN_``, the files are named
``synthetic_*.csv`` and the app shows a banner.

How a synthetic flock is built from the breed standard ``S(t)`` (kg at age t):

1. **True growth**: ``W(t) = S(t) · m · (1 + d · (t − 21) / 21)``.
   ``m ~ Normal(1, growth_multiplier_sd)`` makes the flock heavier or lighter
   overall; ``d ~ Normal(0, late_growth_drift_sd)`` makes it pull ahead of or
   fall behind the standard *as it ages*, so its shape is not just a scaled
   copy of the standard (otherwise curve scaling would win by construction).
2. **Weighing**: observed = ``W(t) · exp(ε)``, ``ε ~ Normal(0, weekly_weight_noise_sd)``;
   each week is skipped with ``missing_weighing_probability``, except the
   sale week, which is always weighed so the backtest has an actual value.
3. **Deaths**: ``Binomial(birds alive, rate)``, where the rate is a baseline plus
   extra first-week mortality, plus an occasional "event" week.
4. **Feed**: mid-week birds alive × the standard's feed for that week × ``m`` ×
   ``Normal(1, feed_noise_sd)``.
"""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd

from flocksense.config import SyntheticConfig
from flocksense.schemas import DAYS_PER_WEEK, Breed
from flocksense.standards import BreedStandard

SYNTHETIC_PREFIX = "SYN_"
SYNTHETIC_FILE_PREFIX = "synthetic_"
_REFERENCE_AGE_DAYS = 21.0  # pivot of the late-growth drift term
_FIRST_START_DATE = date(2025, 1, 6)  # arbitrary, so synthetic dates are clearly not real


def _true_weights(
    standard: BreedStandard, ages: np.ndarray, multiplier: float, drift: float
) -> np.ndarray:
    shape = 1.0 + drift * (ages - _REFERENCE_AGE_DAYS) / _REFERENCE_AGE_DAYS
    return standard.weight_at(ages) * multiplier * np.clip(shape, 0.5, None)


def _weekly_deaths(
    rng: np.random.Generator, cfg: SyntheticConfig, chicks: int, n_weeks: int
) -> tuple[list[int], list[str | None]]:
    deaths, notes, alive = [], [], chicks
    for week in range(1, n_weeks + 1):
        rate_pct = cfg.baseline_weekly_mortality_pct
        if week == 1:
            rate_pct += cfg.first_week_extra_mortality_pct
        note = None
        if week > 1 and rng.random() < cfg.mortality_event_probability:
            rate_pct += rng.uniform(*cfg.mortality_event_pct_range)
            note = "SYNTHETIC: simulated mortality event"
        died = int(rng.binomial(alive, rate_pct / 100.0))
        deaths.append(died)
        notes.append(note)
        alive -= died
    return deaths, notes


def _synthetic_flock(
    rng: np.random.Generator,
    cfg: SyntheticConfig,
    standards: dict[Breed, BreedStandard],
    index: int,
    target_sale_age_days: int,
) -> tuple[dict, list[dict]]:
    flock_id = f"{SYNTHETIC_PREFIX}F{index:03d}"
    breed = Breed(rng.choice(cfg.breeds))
    standard = standards[breed]
    chicks = int(rng.integers(cfg.chicks_placed_range[0], cfg.chicks_placed_range[1] + 1))
    start = _FIRST_START_DATE + timedelta(weeks=int(rng.integers(0, 52)))
    flock = {
        "flock_id": flock_id,
        "farm_code": f"{SYNTHETIC_PREFIX}FARM_{int(rng.integers(1, cfg.n_farms + 1)):02d}",
        "breed": breed.value,
        "start_date": start.isoformat(),
        "chicks_placed": chicks,
        "target_sale_age_days": target_sale_age_days,
        "is_synthetic": True,
    }

    n_weeks = target_sale_age_days // DAYS_PER_WEEK
    ages = np.arange(1, n_weeks + 1) * DAYS_PER_WEEK
    multiplier = rng.normal(1.0, cfg.growth_multiplier_sd)
    drift = rng.normal(0.0, cfg.late_growth_drift_sd)
    observed = _true_weights(standard, ages, multiplier, drift) * np.exp(
        rng.normal(0.0, cfg.weekly_weight_noise_sd, n_weeks)
    )
    skipped = rng.random(n_weeks) < cfg.missing_weighing_probability
    skipped[-1] = False  # the sale-week weight is the backtest's ground truth

    deaths, notes = _weekly_deaths(rng, cfg, chicks, n_weeks)
    alive_end = chicks - np.cumsum(deaths)
    alive_mid = (alive_end + np.array(deaths) + alive_end) / 2.0
    feed_per_bird = np.diff(standard.cum_feed_at(np.concatenate([[0], ages])))
    feed = alive_mid * feed_per_bird * multiplier * rng.normal(1.0, cfg.feed_noise_sd, n_weeks)

    weekly = [
        {
            "flock_id": flock_id,
            "week": week,
            "avg_weight_kg": None if skipped[i] else round(float(observed[i]), 3),
            "feed_kg": round(float(max(feed[i], 0.0)), 1),
            "deaths": deaths[i],
            "notes": notes[i],
        }
        for i, week in enumerate(range(1, n_weeks + 1))
    ]
    return flock, weekly


def generate_synthetic(
    cfg: SyntheticConfig,
    standards: dict[Breed, BreedStandard],
    target_sale_age_days: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Generate ``cfg.n_flocks`` synthetic flocks.

    Seeded with ``cfg.random_seed``: the same config always gives the same data.

    Returns:
        ``(flocks, weekly_records)`` tables in the input-file format, ready
        for validation by ``dataset_from_frames``.
    """
    rng = np.random.default_rng(cfg.random_seed)
    flocks, weekly = [], []
    for index in range(1, cfg.n_flocks + 1):
        flock, rows = _synthetic_flock(rng, cfg, standards, index, target_sale_age_days)
        flocks.append(flock)
        weekly.extend(rows)
    return pd.DataFrame(flocks), pd.DataFrame(weekly)
