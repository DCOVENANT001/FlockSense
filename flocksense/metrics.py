"""Standard broiler performance metrics, computed per week.

All functions are pure and vectorised over one flock's weekly frame.

Conventions (each is a choice that must be defended, so it is stated here):

- **Bird counts are at the end of the week.** ``birds_alive`` after week *w* is
  ``chicks_placed − (deaths in weeks 1..w)``.
- **Average birds alive over a period** is the mean of each week's mid-point
  population, ``(alive at start + alive at end) / 2``. This assumes deaths are
  spread evenly through the week, and it is the denominator for feed per bird.
- **FCR uses only surviving birds' live weight.** Farmers do not weigh dead birds,
  so the feed those birds ate counts as input while their weight is missing from
  the output. This *inflates* FCR slightly compared with a "mortality-corrected"
  FCR, most of all in flocks with high or late mortality.
- **Deaths that were not recorded stay missing.** From that week on,
  ``birds_alive``, livability and cumulative mortality use the *known* deaths
  only, so ``birds_alive`` is the most there can be. Metrics that would silently
  be wrong because of it (feed per bird, live weight, FCR, EPEF) are ``NaN``.
- Metrics that need a weight (ADG, FCR, EPEF) are only computed for weeks in
  which the birds were weighed; other weeks are ``NaN``, never guessed.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from flocksense.dataset import FlockData
from flocksense.schemas import DAYS_PER_WEEK

GRAMS_PER_KG = 1000.0

METRIC_COLUMNS: tuple[str, ...] = (
    "week",
    "age_days",
    "deaths",
    "birds_alive_start",
    "birds_alive",
    "livability_pct",
    "weekly_mortality_pct",
    "cum_mortality_pct",
    "feed_kg",
    "cum_feed_kg",
    "avg_birds_alive",
    "cum_feed_per_bird_kg",
    "avg_weight_kg",
    "adg_g_per_day",
    "total_live_weight_kg",
    "fcr",
    "epef",
)


def birds_alive(deaths: pd.Series, chicks_placed: int) -> pd.Series:
    """Birds alive at the end of each week.

    Formula: ``birds_alive_w = chicks_placed − Σ_{i ≤ w} deaths_i`` (birds).
    """
    return chicks_placed - deaths.cumsum()


def livability_pct(alive: pd.Series, chicks_placed: int) -> pd.Series:
    """Share of placed chicks still alive, in %.

    Formula: ``livability = birds_alive / chicks_placed × 100``.
    """
    return alive / chicks_placed * 100.0


def weekly_mortality_pct(deaths: pd.Series, alive_start: pd.Series) -> pd.Series:
    """Deaths in the week as % of birds alive at the start of that week.

    Formula: ``deaths_w / birds_alive_start_w × 100``.
    """
    return deaths / alive_start.replace(0, np.nan) * 100.0


def cumulative_mortality_pct(deaths: pd.Series, chicks_placed: int) -> pd.Series:
    """All deaths so far as % of chicks placed.

    Formula: ``Σ deaths / chicks_placed × 100`` (equals ``100 − livability``).
    """
    return deaths.cumsum() / chicks_placed * 100.0


def average_birds_alive(alive_start: pd.Series, alive_end: pd.Series) -> pd.Series:
    """Mean population from week 1 to each week, using weekly mid-points (birds).

    Formula: ``mean_{i ≤ w}((alive_start_i + alive_end_i) / 2)``.
    """
    midpoint = (alive_start + alive_end) / 2.0
    return midpoint.expanding().mean()


def cumulative_feed_per_bird_kg(cum_feed_kg: pd.Series, avg_alive: pd.Series) -> pd.Series:
    """Feed eaten per bird so far, in kg/bird.

    Formula: ``cumulative feed (kg) / average birds alive over the period``.
    Comparable with the breed standard's cumulative feed per bird.
    """
    return cum_feed_kg / avg_alive.replace(0, np.nan)


def average_daily_gain_g(weekly: pd.DataFrame) -> pd.Series:
    """Average daily gain between consecutive *weighed* weeks, in g/bird/day.

    Formula: ``(W_now − W_prev) / (age_now − age_prev) × 1000``, where W is
    average weight in kg and age is in days. The first weighed week has no
    earlier weight (hatch weight is not recorded), so it is ``NaN``.
    """
    weighed = weekly.loc[weekly["avg_weight_kg"].notna(), ["avg_weight_kg", "age_days"]]
    gain = weighed["avg_weight_kg"].diff() / weighed["age_days"].diff() * GRAMS_PER_KG
    return gain.reindex(weekly.index)


def feed_conversion_ratio(cum_feed_kg: pd.Series, live_weight_kg: pd.Series) -> pd.Series:
    """Feed conversion ratio (kg feed per kg live weight), weighed weeks only.

    Formula: ``FCR = cumulative feed (kg) / (birds_alive × avg_weight_kg)``.
    Dead-bird weight is excluded (not recorded), which inflates FCR slightly.
    """
    return cum_feed_kg / live_weight_kg.replace(0, np.nan)


def european_production_efficiency_factor(
    livability: pd.Series, avg_weight_kg: pd.Series, age_days: pd.Series, fcr: pd.Series
) -> pd.Series:
    """European Production Efficiency Factor (dimensionless; higher is better).

    Formula: ``EPEF = (livability_% × avg_weight_kg) / (age_days × FCR) × 100``.
    """
    return livability * avg_weight_kg / (age_days * fcr) * 100.0


def compute_weekly_metrics(weekly: pd.DataFrame, chicks_placed: int) -> pd.DataFrame:
    """Compute every metric for one flock, one row per week.

    Args:
        weekly: the flock's records with ``week``, ``avg_weight_kg``, ``feed_kg``
            and ``deaths`` (consecutive weeks starting at 1).
        chicks_placed: number of day-old chicks placed.

    Returns:
        A tidy DataFrame with the columns in ``METRIC_COLUMNS``.
    """
    frame = weekly.sort_values("week").reset_index(drop=True)
    out = pd.DataFrame(
        {
            "week": frame["week"].astype(int),
            "age_days": frame["week"].astype(int) * DAYS_PER_WEEK,
            "deaths": frame["deaths"].astype("Int64"),
            "feed_kg": frame["feed_kg"].astype(float),
            "avg_weight_kg": frame["avg_weight_kg"].astype(float),
        }
    )

    deaths = out["deaths"].astype(float)
    known = deaths.fillna(0).astype(int)
    complete = deaths.notna().cummin()  # False from the first unrecorded week onwards
    out["birds_alive"] = birds_alive(known, chicks_placed)
    out["birds_alive_start"] = out["birds_alive"] + known
    out["livability_pct"] = livability_pct(out["birds_alive"], chicks_placed)
    out["weekly_mortality_pct"] = weekly_mortality_pct(deaths, out["birds_alive_start"])
    out["cum_mortality_pct"] = cumulative_mortality_pct(known, chicks_placed)

    out["cum_feed_kg"] = out["feed_kg"].cumsum(skipna=False)
    out["avg_birds_alive"] = average_birds_alive(out["birds_alive_start"], out["birds_alive"])
    out["cum_feed_per_bird_kg"] = cumulative_feed_per_bird_kg(
        out["cum_feed_kg"], out["avg_birds_alive"]
    ).where(complete)

    out["adg_g_per_day"] = average_daily_gain_g(out)
    out["total_live_weight_kg"] = (out["birds_alive"] * out["avg_weight_kg"]).where(complete)
    out["fcr"] = feed_conversion_ratio(out["cum_feed_kg"], out["total_live_weight_kg"])
    out["epef"] = european_production_efficiency_factor(
        out["livability_pct"], out["avg_weight_kg"], out["age_days"], out["fcr"]
    )
    return out[list(METRIC_COLUMNS)]


def flock_metrics(flock: FlockData) -> pd.DataFrame:
    """Convenience wrapper: ``compute_weekly_metrics`` for a ``FlockData``."""
    return compute_weekly_metrics(flock.weekly, flock.chicks_placed)


def latest_summary(metrics: pd.DataFrame) -> dict[str, float | int | None]:
    """Headline numbers: the latest week, plus FCR from the latest *weighed* week."""
    last = metrics.iloc[-1]
    weighed = metrics[metrics["fcr"].notna()]
    last_weighed = weighed.iloc[-1] if not weighed.empty else None
    feed_per_bird = last["cum_feed_per_bird_kg"]
    return {
        "week": int(last["week"]),
        "birds_alive": int(last["birds_alive"]),
        "cum_mortality_pct": float(last["cum_mortality_pct"]),
        "cum_feed_per_bird_kg": None if pd.isna(feed_per_bird) else float(feed_per_bird),
        "fcr": None if last_weighed is None else float(last_weighed["fcr"]),
        "fcr_week": None if last_weighed is None else int(last_weighed["week"]),
    }
