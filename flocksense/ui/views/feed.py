"""Feed: how much they ate, and how much it takes to grow 1 kg of bird."""

from __future__ import annotations

import streamlit as st

from flocksense.alerts import AlertType
from flocksense.analysis import FlockAnalysis
from flocksense.schemas import DAYS_PER_WEEK
from flocksense.ui import art, palette, words
from flocksense.ui import html as h
from flocksense.ui.views.common import how_we_know


def _to_grow_one_kg(yours: float, normal: float | None, note: str) -> str:
    longest = max(yours, normal or 0)
    bars = h.bar("Your birds", yours, longest, palette.GOOD)
    if normal is not None:
        bars += h.bar("Target", normal, longest, palette.BAR)
    return h.section("Feed to grow 1 kg of bird", bars, h.para(note))


def _estimate_workings(a: FlockAnalysis) -> list[str]:
    e, at_most = a.feed_estimate, " (at most)" if a.weeks_without_deaths else ""
    return [
        f"Feed: {e.bags:g} bags × {e.bag_kg:g} kg = {e.feed_kg:.0f} kg.",
        f"Growth: {e.birds} birds{at_most} × {e.avg_weight_kg:.3f} kg, minus "
        f"{a.flock.chicks_placed} chicks × {e.chick_weight_kg * 1000:.0f} g = {e.gain_kg:.1f} kg.",
        f"{e.feed_kg:.0f} ÷ {e.gain_kg:.1f} = {e.fcr:.2f}, an estimate up to day {e.age_days}.",
        "More deaths than we know of would make it higher." if at_most else "",
    ]


def _measured_workings(a: FlockAnalysis) -> list[str]:
    high = [x.week for x in a.alerts if x.type is AlertType.FEED_EFFICIENCY]
    used = words.and_list([str(w) for w in high]) if high else ""
    return [
        "All the feed so far, divided by the weight of the birds alive.",
        f"Too much feed for the growth in week {used}." if high else "",
    ]


def render(a: FlockAnalysis) -> None:
    s, e = a.summary, a.feed_estimate
    value, name = words.feed_row(a)
    st.html(h.page_top(art.SACK, value, name, palette.FEED))
    if e:
        note = f"Estimate, if one bag is {e.bag_kg:g} kg. Less is better."
        if not a.breed_confirmed:
            note += f" {words.REFERENCE_ONLY}."
        body = _to_grow_one_kg(e.fcr, e.reference_fcr, note)
        steps = ("Tell us the weight on the feed bag.", "Count the bags every week.")
        workings = _estimate_workings(a)
    elif s["fcr"] is not None:
        normal = words.expected_fcr(a, s["fcr_week"] * DAYS_PER_WEEK)
        verdict = words.feed_verdict(s["fcr"], normal).phrase if normal else ""
        body = _to_grow_one_kg(s["fcr"], normal, f"{verdict} Less is better.".strip())
        steps = ("Do not let feed spill.", "Keep feed bags dry.")
        workings = _measured_workings(a)
    else:
        body, workings = "", ["We need weight, feed and deaths for every week to work this out."]
        steps = ("Weigh the birds.", "Write down feed and deaths every week.")
    st.html(body + h.todo(*steps))
    how_we_know(a, *workings)
