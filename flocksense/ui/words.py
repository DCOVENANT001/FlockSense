"""Plain-words versions of the numbers, for farmers rather than analysts.

Pure functions (no Streamlit), so every sentence the app shows can be tested.
Thresholds come from ``config.yaml`` through the analysis, never from here.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import StrEnum

import pandas as pd

from flocksense.alerts import AlertType, Severity
from flocksense.analysis import FlockAnalysis
from flocksense.config import get_settings
from flocksense.predict import Method, Prediction
from flocksense.schemas import DAYS_PER_WEEK

NOT_RECORDED = "not recorded"
REFERENCE_ONLY = "Reference only, breed not confirmed"
ROUGH_ESTIMATE = "Rough estimate. Gets better with each weigh-in."
TAGLINE = "FlockSense · tracks and predicts broiler growth for small farms."

_MAX_WEEKS_NAMED = 3  # more than this and the birds tile gives only the total

# Within this many % of the breed target, a size or feed figure reads as "on target".
_ON_TARGET_PCT = 2


class View(StrEnum):
    """The app's screens: home, and one short page per subject."""

    HOME = "home"
    WEIGHT = "weight"
    BIRDS = "birds"
    FEED = "feed"


class Tone(StrEnum):
    """Good news, something to do, or act now."""

    GOOD = "good"
    WATCH = "watch"
    BAD = "bad"


@dataclass(frozen=True)
class Verdict:
    """A short phrase and how good or bad it is, e.g. ("7% bigger", GOOD)."""

    phrase: str
    tone: Tone


@dataclass(frozen=True)
class Problem:
    """A problem in the latest week: what is wrong, what to do, and where to read more."""

    title: str
    line: str
    tone: Tone
    view: View


_WARNINGS = {
    AlertType.MORTALITY_SPIKE: (
        "Too many birds died this week.",
        "Check heat, water, feed and sick birds.",
        View.BIRDS,
    ),
    AlertType.GROWTH_LAG: (
        "Your birds are too small.",
        "Check feed, water and warmth.",
        View.WEIGHT,
    ),
    AlertType.FEED_EFFICIENCY: (
        "Too much feed for the growth.",
        "Look for spilled or spoiled feed.",
        View.FEED,
    ),
}


def kg(value: float) -> str:
    return f"{value:.2f} kg"


def days_word(days: int) -> str:
    return "1 day" if days == 1 else f"{days} days"


def day_month(ts: pd.Timestamp) -> str:
    """'1 Sep' (no leading zero, on every platform)."""
    return f"{ts.day} {ts:%b}"


def farm_title(analysis: FlockAnalysis) -> str:
    """Whose birds these are. Synthetic flocks are always named "Practice flock"."""
    flock = analysis.flock
    if flock.is_synthetic:
        return "Practice flock"
    return flock.farm_name or flock.flock_id


def subtitle(analysis: FlockAnalysis) -> str:
    """What this app is and whose numbers these are, for someone seeing it first."""
    flock = analysis.flock
    birds = f"{flock.chicks_placed:,} broilers"
    if flock.is_synthetic:
        return f"{TAGLINE} Practice data: {birds}, made up."
    where = f", {flock.location}" if flock.location else ""
    return f"{TAGLINE} Real data: {birds}{where}."


def and_list(items: list[str]) -> str:
    """['a', 'b', 'c'] -> 'a, b and c'."""
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}"


def missing_deaths(analysis: FlockAnalysis) -> str:
    """'Week 3 deaths were not recorded.' or '' when nothing is missing."""
    weeks = analysis.weeks_without_deaths
    if not weeks:
        return ""
    names = and_list([str(w) for w in weeks])
    return f"Week {names} deaths were {NOT_RECORDED}."


def assumptions(analysis: FlockAnalysis) -> list[str]:
    """Everything the screen takes for granted because the farmer did not record it."""
    flock, estimate = analysis.flock, analysis.feed_estimate
    out = []
    if not flock.start_date_confirmed:
        out.append(
            f"Start date {day_month(flock.start_date)} {flock.start_date.year} is not confirmed. "
            "The birds' age depends on it."
        )
    if not analysis.breed_confirmed:
        out.append(
            "The breed is not confirmed. The target is the average of Ross 308 and Cobb 500, "
            "for reference only."
        )
    if analysis.weeks_without_deaths:
        out.append(
            f"{missing_deaths(analysis)} We count only the deaths we know about, so fewer birds "
            "may be alive."
        )
    if estimate:
        out.append(
            f"We assume one feed bag is {estimate.bag_kg:g} kg. The real bag size is not confirmed."
        )
        out.append(
            f"We assume each chick weighed about {estimate.chick_weight_kg * 1000:.0f} g on day 0."
        )
    if analysis.standard.is_placeholder:
        out.append("The target numbers are stand-ins until the official breed charts are added.")
    if out:
        out.append(f"We assume selling day is day {flock.target_sale_age_days}.")
    return out


def sale_week(analysis: FlockAnalysis) -> int:
    return math.ceil(analysis.flock.target_sale_age_days / DAYS_PER_WEEK)


def days_to_sale(analysis: FlockAnalysis) -> int:
    """Days from the last recorded week to the planned sale age (never negative)."""
    last_age = int(analysis.metrics["age_days"].iloc[-1])
    return max(analysis.flock.target_sale_age_days - last_age, 0)


def latest_weighed(analysis: FlockAnalysis) -> pd.Series | None:
    """The most recent weighed week that has a breed comparison, or None."""
    rows = analysis.metrics[analysis.metrics["pct_of_standard"].notna()]
    return None if rows.empty else rows.iloc[-1]


def size_verdict(pct_of_standard: float) -> Verdict:
    """How big the birds are compared with the breed target for their age."""
    growth = get_settings().alerts.growth
    diff = round(pct_of_standard - 100)
    if diff >= _ON_TARGET_PCT:
        return Verdict(f"{diff}% bigger", Tone.GOOD)
    if diff > -_ON_TARGET_PCT:
        return Verdict("On target", Tone.GOOD)
    phrase = f"{-diff}% smaller"
    if pct_of_standard < growth.pct_of_standard_threshold:
        return Verdict(phrase, Tone.BAD)
    return Verdict(phrase, Tone.WATCH)


def compared_with_target(analysis: FlockAnalysis) -> str:
    """'13% smaller than the breed target.' for the latest weigh-in, or ''."""
    row = latest_weighed(analysis)
    if row is None:
        return ""
    phrase = size_verdict(row["pct_of_standard"]).phrase
    line = (
        "On target for their age." if phrase == "On target" else f"{phrase} than the breed target."
    )
    return line if analysis.breed_confirmed else f"{line} Breed not confirmed."


def expected_fcr(analysis: FlockAnalysis, age_days: float) -> float | None:
    standard = analysis.standard
    if not standard.min_age <= age_days <= standard.max_age:
        return None
    return float(standard.fcr_at(age_days))


def feed_verdict(fcr: float, normal_fcr: float) -> Verdict:
    """Feed needed per kg of growth, compared with the breed target (lower is better)."""
    ratio = fcr / normal_fcr
    if ratio <= 1 + _ON_TARGET_PCT / 100:
        return Verdict("Your birds use feed well.", Tone.GOOD)
    if ratio <= get_settings().alerts.feed_efficiency.fcr_ratio_threshold:
        return Verdict("Your birds use a little more feed than the target.", Tone.WATCH)
    return Verdict("Your birds use too much feed.", Tone.BAD)


def warning(analysis: FlockAnalysis) -> Problem | None:
    """The worst problem in the latest week, or None when there is nothing to act on.

    Growth and feed are only judged against the target when the breed is known.
    """
    recent = [
        a
        for a in analysis.alerts
        if a.week == analysis.summary["week"]
        and (analysis.breed_confirmed or a.type is AlertType.MORTALITY_SPIKE)
    ]
    if not recent:
        return None
    worst = min(recent, key=lambda a: a.severity is not Severity.HIGH)
    title, line, view = _WARNINGS[worst.type]
    return Problem(title, line, Tone.BAD if worst.severity is Severity.HIGH else Tone.WATCH, view)


def growth(analysis: FlockAnalysis) -> tuple[str, str, str]:
    """(lead-in, big number, what changed) for the main panel."""
    weighed = analysis.metrics[analysis.metrics["avg_weight_kg"].notna()]
    if weighed.empty:
        return "How big are your birds?", "Weigh them", "Weigh about 20 birds and write it down."
    last = weighed.iloc[-1]
    week = int(last["week"])
    lead = "Each bird weighs"
    if week != analysis.summary["week"]:
        lead = f"Each bird weighed, in week {week}"
    if len(weighed) == 1:
        return lead, kg(last["avg_weight_kg"]), "Weigh again next week to see them grow."
    previous = weighed.iloc[-2]
    gain = last["avg_weight_kg"] - previous["avg_weight_kg"]
    weeks = week - int(previous["week"])
    span = "one week" if weeks == 1 else f"{weeks} weeks"
    return (
        lead,
        kg(last["avg_weight_kg"]),
        f"{'Up' if gain >= 0 else 'Down'} {kg(abs(gain))} in {span}",
    )


def sale_tile(analysis: FlockAnalysis) -> tuple[str, str]:
    """(value, note) for selling day: the expected weight, or how long is left."""
    days, p = days_to_sale(analysis), analysis.prediction
    if days == 0:
        return "Today", "They have reached selling age."
    if p and p.rough:
        return f"{p.point_kg:.1f} kg", f"in {days_word(days)}. Rough: {rough_range(p)}."
    if p:
        return kg(p.point_kg), f"each, in {days_word(days)}"
    return days_word(days), f"to go. {weigh_ins_needed(analysis)}"


def rough_range(p: Prediction) -> str:
    return f"{p.lo_kg:.1f} to {p.hi_kg:.1f} kg"


def weigh_ins_needed(analysis: FlockAnalysis) -> str:
    """What it takes to get a selling weight, when there is none yet."""
    needed = get_settings().prediction.curve_scaling.rough_min_weighed_points
    missing = needed - int(analysis.metrics["avg_weight_kg"].notna().sum())
    if missing <= 0:  # enough weigh-ins, so something else is in the way
        return "No selling weight for this selling age."
    return f"{missing} more weigh-in{'' if missing == 1 else 's'} to see the weight."


def birds_tile(analysis: FlockAnalysis) -> tuple[str, str]:
    """(alive, note). The note names the weeks birds died in while they are few."""
    alive = analysis.summary["birds_alive"]
    note = f"{analysis.flock.chicks_placed - alive:,} died"
    recorded = analysis.metrics.dropna(subset=["deaths"])
    weeks = [f"{int(r.deaths):,} in week {r.week}" for r in recorded.itertuples() if r.deaths]
    if 1 < len(weeks) <= _MAX_WEEKS_NAMED:
        note += f": {and_list(weeks)}"
    if analysis.weeks_without_deaths:
        missing = and_list([str(w) for w in analysis.weeks_without_deaths])
        note += f". Week {missing} {NOT_RECORDED} yet"
    return f"{alive:,}", f"{note}."


def feed_tile(analysis: FlockAnalysis) -> tuple[str, str]:
    value, _ = feed_row(analysis)
    if analysis.feed_estimate:
        return value, "so far"
    if analysis.summary["cum_feed_per_bird_kg"] is None:
        return "?", NOT_RECORDED
    return value, "by each bird"


def weight_row(analysis: FlockAnalysis) -> tuple[str, str]:
    """(number, few words) for the home row and the top of the weight page."""
    weighed = analysis.metrics[analysis.metrics["avg_weight_kg"].notna()]
    if weighed.empty:
        return "Not weighed", "yet"
    last = weighed.iloc[-1]
    week = int(last["week"])
    when = "one bird now" if week == analysis.summary["week"] else f"one bird, week {week}"
    return kg(last["avg_weight_kg"]), when


def birds_row(analysis: FlockAnalysis) -> tuple[str, str]:
    alive = analysis.summary["birds_alive"]
    lost = analysis.flock.chicks_placed - alive
    more = " or more" if analysis.weeks_without_deaths else ""
    return f"{alive:,} alive", f"{lost:,}{more} died"


def feed_row(analysis: FlockAnalysis) -> tuple[str, str]:
    estimate, eaten = analysis.feed_estimate, analysis.summary["cum_feed_per_bird_kg"]
    if estimate:
        bags = f"{estimate.bags:g} bag{'' if estimate.bags == 1 else 's'}"
        return bags, "of feed eaten"
    if eaten is None:
        return "Feed", NOT_RECORDED
    return kg(eaten), "feed per bird"


@dataclass(frozen=True)
class WeekRow:
    """One week of the farmer's own records, ready to show. "" means not recorded."""

    week: int
    weight: str
    feed: str
    died: str
    alive: str


def feed_heading(analysis: FlockAnalysis) -> str:
    """Bags are a running total; kilograms are for that week alone."""
    in_bags = analysis.flock.weekly["cum_feed_bags"].notna().any()
    return "Feed so far" if in_bags else "Feed"


def week_rows(analysis: FlockAnalysis) -> list[WeekRow]:
    """The records week by week. Alive is "91 or fewer" once a death count is missing."""
    bags = analysis.flock.weekly.set_index("week")["cum_feed_bags"]
    counts_in_bags = bags.notna().any()
    first_gap = min(analysis.weeks_without_deaths, default=math.inf)
    rows = []
    for r in analysis.metrics.itertuples():
        if counts_in_bags:
            total = bags.get(r.week)
            feed = "" if pd.isna(total) else f"{total:g} bag{'' if total == 1 else 's'}"
        else:
            feed = "" if pd.isna(r.feed_kg) else f"{r.feed_kg:,.0f} kg"
        rows.append(
            WeekRow(
                week=int(r.week),
                weight="" if pd.isna(r.avg_weight_kg) else kg(r.avg_weight_kg),
                feed=feed,
                died="" if pd.isna(r.deaths) else f"{int(r.deaths):,}",
                alive=f"{int(r.birds_alive):,}" + (" or fewer" if r.week >= first_gap else ""),
            )
        )
    return rows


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
        f"You weighed your birds {times}. We compared each weigh-in with the breed target for "
        f"that age, giving the most weight to the latest one, and assume they keep growing that "
        f"way until day {p.target_age_days}."
    )
