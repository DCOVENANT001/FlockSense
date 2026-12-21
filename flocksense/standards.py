"""Breed growth standards: loading, interpolation and comparison.

A breed standard is the breeder company's published table of expected body
weight and cumulative feed per bird by age, for example the Aviagen Ross 308 or
Cobb-Vantress Cobb 500 performance objectives.

**Interpolation.** Tables are given at fixed ages; farm records may fall
between them. Values in between are found with PCHIP (piecewise cubic Hermite
interpolation). Unlike an ordinary cubic spline, PCHIP **never overshoots**:
if the table rises, the interpolated curve also rises, so it cannot invent a
dip or bump in a growth curve.

**Placeholders.** Until the official values are transcribed, the CSVs in
``data/breed_standards/`` are placeholders whose ``source`` starts with
``PLACEHOLDER``. ``BreedStandard.is_placeholder`` exposes this so the UI and the
README can warn.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
from numpy.typing import ArrayLike, NDArray
from scipy.interpolate import PchipInterpolator

from flocksense.config import get_settings
from flocksense.growth import GompertzParams, fit_gompertz_free
from flocksense.paths import repo_path
from flocksense.schemas import Breed

STANDARD_COLUMNS = ("age_days", "body_weight_kg", "cum_feed_kg_per_bird", "source", "source_year")
PLACEHOLDER_PREFIX = "PLACEHOLDER"


class BreedStandardError(ValueError):
    """A breed-standard table is malformed or not monotonic."""


@dataclass(frozen=True, eq=False)  # eq=False: hash by identity so results can be cached
class BreedStandard:
    """One breed's growth standard with PCHIP interpolators.

    Attributes:
        breed: the breed this table describes (``unknown`` for the averaged curve).
        table: the table, sorted by age.
        source: citation of where the numbers come from.
        is_placeholder: True if the numbers are NOT official values.
        is_averaged: True for the ``unknown``-breed mean of several standards.
    """

    breed: Breed
    table: pd.DataFrame
    source: str
    is_placeholder: bool
    is_averaged: bool = False
    _weight: PchipInterpolator = field(init=False, repr=False)
    _feed: PchipInterpolator = field(init=False, repr=False)

    def __post_init__(self) -> None:
        ages = self.table["age_days"].to_numpy(float)
        object.__setattr__(self, "_weight", PchipInterpolator(ages, self.table["body_weight_kg"]))
        object.__setattr__(
            self, "_feed", PchipInterpolator(ages, self.table["cum_feed_kg_per_bird"])
        )

    @property
    def min_age(self) -> float:
        return float(self.table["age_days"].min())

    @property
    def max_age(self) -> float:
        return float(self.table["age_days"].max())

    @property
    def hatch_weight_kg(self) -> float:
        """Body weight at the youngest age in the table (day 0 in official tables)."""
        return float(self.table["body_weight_kg"].iloc[0])

    def _check_range(self, ages: NDArray) -> None:
        if np.any(ages < self.min_age) or np.any(ages > self.max_age):
            raise ValueError(
                f"Age outside the {self.breed.value} standard's range "
                f"({self.min_age:g} to {self.max_age:g} days); refusing to extrapolate."
            )

    def weight_at(self, age_days: ArrayLike) -> NDArray[np.float64]:
        """Expected body weight in kg at ``age_days`` (PCHIP interpolation)."""
        ages = np.asarray(age_days, dtype=float)
        self._check_range(ages)
        return self._weight(ages)

    def cum_feed_at(self, age_days: ArrayLike) -> NDArray[np.float64]:
        """Expected cumulative feed per bird in kg at ``age_days``."""
        ages = np.asarray(age_days, dtype=float)
        self._check_range(ages)
        return self._feed(ages)

    def fcr_at(self, age_days: ArrayLike) -> NDArray[np.float64]:
        """Standard-implied FCR: ``cumulative feed per bird / body weight`` (kg/kg)."""
        return self.cum_feed_at(age_days) / self.weight_at(age_days)

    @property
    def gompertz(self) -> GompertzParams:
        """Gompertz curve fitted to this standard (used to initialise flock fits)."""
        return _fit_standard_gompertz(self)


@cache
def _fit_standard_gompertz(standard: BreedStandard) -> GompertzParams:
    return fit_gompertz_free(standard.table["age_days"], standard.table["body_weight_kg"])


# --------------------------------------------------------------------------- #
# Loading and checking tables
# --------------------------------------------------------------------------- #


def check_standard_table(table: pd.DataFrame, name: str) -> pd.DataFrame:
    """Validate a breed-standard table and return it sorted by age.

    Rules: required columns present; numbers are numeric and non-negative;
    ages unique; body weight strictly increasing with age; cumulative feed
    never decreasing (it is 0 on day 0 and can only grow).

    Raises:
        BreedStandardError: describing the first rule broken.
    """
    missing = [c for c in STANDARD_COLUMNS if c not in table.columns]
    if missing:
        raise BreedStandardError(f"{name}: missing column(s) {', '.join(missing)}")

    numeric = ["age_days", "body_weight_kg", "cum_feed_kg_per_bird"]
    out = table.copy()
    out[numeric] = out[numeric].apply(pd.to_numeric, errors="coerce")
    if out[numeric].isna().any().any():
        raise BreedStandardError(f"{name}: non-numeric or empty values in {numeric}")
    if (out[numeric] < 0).any().any():
        raise BreedStandardError(f"{name}: negative values are not allowed")

    out = out.sort_values("age_days", ignore_index=True)
    if out["age_days"].duplicated().any():
        raise BreedStandardError(f"{name}: duplicate ages")
    if (
        not out["body_weight_kg"].is_monotonic_increasing
        or out["body_weight_kg"].duplicated().any()
    ):
        raise BreedStandardError(f"{name}: body_weight_kg must strictly increase with age")
    if not out["cum_feed_kg_per_bird"].is_monotonic_increasing:
        raise BreedStandardError(f"{name}: cum_feed_kg_per_bird must not decrease with age")
    return out


def load_standard_file(path: str | Path, breed: Breed) -> BreedStandard:
    """Load one ``<breed>.csv`` file into a ``BreedStandard``."""
    path = Path(path)
    table = check_standard_table(pd.read_csv(path), path.name)
    sources = sorted(set(table["source"].astype(str)))
    return BreedStandard(
        breed=breed,
        table=table,
        source="; ".join(sources),
        is_placeholder=any(s.strip().upper().startswith(PLACEHOLDER_PREFIX) for s in sources),
    )


def average_standard(standards: list[BreedStandard]) -> BreedStandard:
    """Mean of several standards, used for flocks of ``unknown`` breed.

    The curves are evaluated on the union of their ages within the range they
    all cover, then averaged point by point. The result is flagged as averaged
    so the UI can say the benchmark is less specific.
    """
    if not standards:
        raise BreedStandardError("No breed standards available to average.")
    low = max(s.min_age for s in standards)
    high = min(s.max_age for s in standards)
    ages = np.unique(np.concatenate([s.table["age_days"].to_numpy(float) for s in standards]))
    ages = ages[(ages >= low) & (ages <= high)]
    table = pd.DataFrame(
        {
            "age_days": ages,
            "body_weight_kg": np.mean([s.weight_at(ages) for s in standards], axis=0),
            "cum_feed_kg_per_bird": np.mean([s.cum_feed_at(ages) for s in standards], axis=0),
        }
    )
    names = ", ".join(s.breed.value for s in standards)
    table["source"] = f"Mean of: {names}"
    table["source_year"] = np.nan
    return BreedStandard(
        breed=Breed.UNKNOWN,
        table=table,
        source=f"Mean of {names}",
        is_placeholder=any(s.is_placeholder for s in standards),
        is_averaged=True,
    )


@cache
def load_standards(directory: str | None = None) -> dict[Breed, BreedStandard]:
    """Load every available breed standard, plus the ``unknown``-breed average.

    Args:
        directory: folder with ``<breed>.csv`` files; defaults to the configured one.
    """
    folder = repo_path(directory or get_settings().paths.breed_standards_dir)
    standards = {
        breed: load_standard_file(folder / f"{breed.value}.csv", breed)
        for breed in Breed
        if breed is not Breed.UNKNOWN and (folder / f"{breed.value}.csv").exists()
    }
    standards[Breed.UNKNOWN] = average_standard(list(standards.values()))
    return standards


def get_standard(breed: Breed | str, directory: str | None = None) -> BreedStandard:
    """Return the standard for ``breed`` (``unknown`` returns the averaged curve)."""
    breed = Breed(breed)
    standards = load_standards(directory)
    if breed not in standards:
        raise BreedStandardError(f"No breed standard file for '{breed.value}'.")
    return standards[breed]


def expected_weight(breed: Breed | str, age_days: ArrayLike) -> NDArray[np.float64]:
    """Expected body weight (kg) for ``breed`` at ``age_days``, PCHIP-interpolated."""
    return get_standard(breed).weight_at(age_days)


def pct_of_standard(metrics: pd.DataFrame, standard: BreedStandard) -> pd.Series:
    """Each weighed week's average weight as % of the breed standard at that age.

    Formula: ``avg_weight_kg / expected_weight(age_days) × 100``. Unweighed weeks
    are ``NaN``.
    """
    expected = standard.weight_at(metrics["age_days"].to_numpy(float))
    return pd.Series(
        metrics["avg_weight_kg"].to_numpy() / expected * 100.0,
        index=metrics.index,
        name="pct_of_standard",
    )
