"""Plain-words versions of the numbers, for farmers rather than analysts.

Pure functions (no Streamlit), so every sentence the app shows can be tested.
Thresholds come from ``config.yaml`` through the analysis, never from here.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import StrEnum

import pandas as pd

from flocksense.alerts import Alert, AlertType, Severity
from flocksense.analysis import FlockAnalysis
from flocksense.config import get_settings
from flocksense.predict import Method
from flocksense.schemas import DAYS_PER_WEEK

# Within this many % of normal, a size or feed figure reads as "about normal".
_ABOUT_NORMAL_PCT = 2


class View(StrEnum):
    """The app's screens: the home dashboard and one explanation per card."""

    HOME = "home"
    WEIGHT = "weight"
    SIZE = "size"
    BIRDS = "birds"
    FEED = "feed"


class Tone(StrEnum):
    """Colour of a status chip: good news, worth a look, or act now."""

    GOOD = "good"
    WATCH = "watch"
    BAD = "bad"


@dataclass(frozen=True)
class Verdict:
    """A short phrase plus a chip, e.g. ("7% bigger", "Good", GOOD)."""

    phrase: str
    chip: str
    tone: Tone


@dataclass(frozen=True)
class Check:
    """One row of "Things to check": a short title, one line of advice, and where it links."""

    week: int
    title: str
    detail: str
    view: View
    urgent: bool


def kg(value: float) -> str:
    return f"{value:.2f} kg"


def day_month(ts: pd.Timestamp) -> str:
    """'1 Sep' (no leading zero, on every platform)."""
    return f"{ts.day} {ts:%b}"


def sale_week(analysis: FlockAnalysis) -> int:
    return math.ceil(analysis.flock.target_sale_age_days / DAYS_PER_WEEK)


def days_to_sale(analysis: FlockAnalysis) -> int:
    """Days from the last recorded week to the planned sale age (never negative)."""
    last_age = int(analysis.metrics["age_days"].iloc[-1])
    return max(analysis.flock.target_sale_age_days - last_age, 0)


def per_hundred(pct: float) -> str:
    """4.0 -> 'about 4 in every 100'. Easier to picture than a percentage."""
    rounded = round(pct)
    if rounded < 1:
        return "fewer than 1 in every 100" if pct > 0 else "none"
    return f"about {rounded} in every 100"


def latest_weighed(analysis: FlockAnalysis) -> pd.Series | None:
    """The most recent weighed week that has a breed comparison, or None."""
    rows = analysis.metrics[analysis.metrics["pct_of_standard"].notna()]
    return None if rows.empty else rows.iloc[-1]


def size_verdict(pct_of_standard: float) -> Verdict:
    """How big the birds are compared with normal for their age."""
    growth = get_settings().alerts.growth
    diff = round(pct_of_standard - 100)
    if diff >= _ABOUT_NORMAL_PCT:
        return Verdict(f"{diff}% bigger", "Good", Tone.GOOD)
    if diff > -_ABOUT_NORMAL_PCT:
        return Verdict("About normal", "Good", Tone.GOOD)
    phrase = f"{-diff}% smaller"
    if pct_of_standard < growth.high_severity_pct_of_standard:
        return Verdict(phrase, "Act now", Tone.BAD)
    if pct_of_standard < growth.pct_of_standard_threshold:
        return Verdict(phrase, "Too small", Tone.BAD)
    return Verdict(phrase, "Keep an eye on it", Tone.WATCH)


def expected_fcr(analysis: FlockAnalysis, age_days: float) -> float | None:
    standard = analysis.standard
    if not standard.min_age <= age_days <= standard.max_age:
        return None
    return float(standard.fcr_at(age_days))


def feed_verdict(fcr: float, normal_fcr: float) -> Verdict:
    """Feed needed per kg of growth, compared with normal (lower is better)."""
    ratio = fcr / normal_fcr
    if ratio <= 1 + _ABOUT_NORMAL_PCT / 100:
        return Verdict("Your birds use feed well.", "Good", Tone.GOOD)
    if ratio <= get_settings().alerts.feed_efficiency.fcr_ratio_threshold:
        return Verdict("Your birds use a little more feed than normal.", "A bit high", Tone.WATCH)
    return Verdict("Your birds use too much feed.", "Too high", Tone.BAD)


def headline(analysis: FlockAnalysis) -> str:
    """The one sentence at the top of the home screen."""
    latest_week = analysis.summary["week"]
    recent = [a for a in analysis.alerts if a.week == latest_week]
    if any(a.severity is Severity.HIGH for a in recent):
        return "Your birds need a look this week."
    if any(a.type is AlertType.GROWTH_LAG for a in recent):
        return "Your birds are growing a bit slowly."
    return "Your birds are doing well."


def _check(alert: Alert, metrics: pd.DataFrame) -> Check:
    row = metrics.loc[metrics["week"] == alert.week].iloc[0]
    urgent = alert.severity is Severity.HIGH
    if alert.type is AlertType.MORTALITY_SPIKE:
        return Check(
            alert.week,
            f"More birds died in week {alert.week}",
            f"{int(row['deaths'])} birds. Check for heat, sickness, water and feed.",
            View.BIRDS,
            urgent,
        )
    if alert.type is AlertType.GROWTH_LAG:
        return Check(
            alert.week,
            f"Birds were small in week {alert.week}",
            f"{row['pct_of_standard']:.0f}% of normal size. Check feed, water and warmth.",
            View.SIZE,
            urgent,
        )
    return Check(
        alert.week,
        f"Too much feed used in week {alert.week}",
        "Check for spilled or spoiled feed, and for sick birds.",
        View.FEED,
        urgent,
    )


def checks(analysis: FlockAnalysis) -> list[Check]:
    """Alerts as short plain-words rows, newest week first."""
    rows = [_check(a, analysis.metrics) for a in analysis.alerts]
    return sorted(rows, key=lambda c: (-c.week, not c.urgent))


def method_in_words(analysis: FlockAnalysis) -> str:
    """How the sale-weight guess was made, without jargon."""
    p = analysis.prediction
    times = "once" if p.n_points_used == 1 else f"{p.n_points_used} times"
    if p.method is Method.GOMPERTZ:
        return (
            f"You weighed your birds {times}. We drew a growth curve through those weigh-ins "
            f"and followed it to day {p.target_age_days}."
        )
    return (
        f"You weighed your birds {times}. We compared each weigh-in with normal for that age, "
        f"giving the most weight to the latest one, and assume they keep growing that way until "
        f"day {p.target_age_days}."
    )
