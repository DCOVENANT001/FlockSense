"""Typed, validated access to ``config.yaml``.

The YAML file is parsed into pydantic models so that a typo or an impossible
value (for example a negative threshold) fails loudly at start-up instead of
silently changing results.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from flocksense.paths import CONFIG_FILE


class _Strict(BaseModel):
    """Base model that rejects unknown keys (catches typos in config.yaml)."""

    model_config = ConfigDict(extra="forbid", frozen=True)


class PathsConfig(_Strict):
    breed_standards_dir: str
    synthetic_dir: str
    real_dir: str
    public_dir: str
    templates_dir: str
    figures_dir: str
    calibration_file: str


class PrivacyConfig(_Strict):
    public_flocks: tuple[str, ...]


class DefaultsConfig(_Strict):
    target_sale_age_days: int = Field(gt=0)
    app_method: Literal["curve_scaling", "gompertz"]


class AssumptionsConfig(_Strict):
    feed_bag_kg: float = Field(gt=0, le=100)
    chick_weight_kg: float = Field(gt=0, lt=0.1)


class MortalityAlertConfig(_Strict):
    pct_of_alive_threshold: float = Field(gt=0)
    trailing_mean_multiplier: float = Field(gt=1)
    min_deaths_for_trailing_rule: int = Field(ge=1)
    high_severity_pct: float = Field(gt=0)


class GrowthAlertConfig(_Strict):
    pct_of_standard_threshold: float = Field(gt=0, le=100)
    high_severity_pct_of_standard: float = Field(gt=0, le=100)


class FeedEfficiencyAlertConfig(_Strict):
    fcr_ratio_threshold: float = Field(gt=1)
    high_severity_fcr_ratio: float = Field(gt=1)


class AlertsConfig(_Strict):
    mortality: MortalityAlertConfig
    growth: GrowthAlertConfig
    feed_efficiency: FeedEfficiencyAlertConfig


class CurveScalingConfig(_Strict):
    recency_half_life_weeks: float = Field(gt=0)
    min_residuals_for_empirical_interval: int = Field(ge=1)
    fallback_relative_half_width: float = Field(gt=0, lt=1)
    rough_relative_half_width: float = Field(gt=0, lt=1)
    rough_min_weighed_points: int = Field(ge=1)


class GompertzConfig(_Strict):
    min_weighed_points: int = Field(ge=3)
    monte_carlo_draws: int = Field(ge=100)
    random_seed: int
    asymptote_bounds_multiplier: tuple[float, float]
    rate_bounds_per_day: tuple[float, float]
    plausible_pct_of_standard: tuple[float, float]
    max_fit_iterations: int = Field(ge=100)

    @model_validator(mode="after")
    def _bounds_are_ordered(self) -> GompertzConfig:
        for name in (
            "asymptote_bounds_multiplier",
            "rate_bounds_per_day",
            "plausible_pct_of_standard",
        ):
            low, high = getattr(self, name)
            if not 0 < low < high:
                raise ValueError(f"{name} must satisfy 0 < low < high, got {low}, {high}")
        return self


class PredictionConfig(_Strict):
    interval_lower_quantile: float = Field(gt=0, lt=0.5)
    interval_upper_quantile: float = Field(gt=0.5, lt=1)
    curve_scaling: CurveScalingConfig
    gompertz: GompertzConfig

    @property
    def nominal_coverage(self) -> float:
        """Coverage the interval is meant to achieve, e.g. 0.90 for 5th to 95th."""
        return self.interval_upper_quantile - self.interval_lower_quantile


class BacktestConfig(_Strict):
    cutoff_weeks: list[int]


class SyntheticConfig(_Strict):
    random_seed: int
    n_flocks: int = Field(ge=1)
    n_farms: int = Field(ge=1)
    breeds: list[str]
    chicks_placed_range: tuple[int, int]
    growth_multiplier_sd: float = Field(ge=0)
    late_growth_drift_sd: float = Field(ge=0)
    weekly_weight_noise_sd: float = Field(ge=0)
    missing_weighing_probability: float = Field(ge=0, lt=1)
    baseline_weekly_mortality_pct: float = Field(ge=0)
    first_week_extra_mortality_pct: float = Field(ge=0)
    mortality_event_probability: float = Field(ge=0, le=1)
    mortality_event_pct_range: tuple[float, float]
    feed_noise_sd: float = Field(ge=0)


class Settings(_Strict):
    """The whole of ``config.yaml``."""

    paths: PathsConfig
    privacy: PrivacyConfig
    defaults: DefaultsConfig
    assumptions: AssumptionsConfig
    alerts: AlertsConfig
    prediction: PredictionConfig
    backtest: BacktestConfig
    synthetic: SyntheticConfig


def load_settings(path: Path | str = CONFIG_FILE) -> Settings:
    """Read and validate a config file. Raises ``pydantic.ValidationError`` on bad values."""
    with Path(path).open(encoding="utf-8") as handle:
        return Settings.model_validate(yaml.safe_load(handle))


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the repository's ``config.yaml``, loaded once and cached."""
    return load_settings(CONFIG_FILE)
