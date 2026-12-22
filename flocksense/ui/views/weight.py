"""Weight: how heavy the birds are now, and what to expect on selling day."""

from __future__ import annotations

import streamlit as st

from flocksense.analysis import FlockAnalysis
from flocksense.predict import METHOD_LABELS
from flocksense.ui import art, palette, svg, words
from flocksense.ui import html as h
from flocksense.ui.views.common import growth_graph, how_we_know
from flocksense.ui.words import Tone


def _selling_day(a: FlockAnalysis) -> str:
    p = a.prediction
    if p is None:
        return h.section(
            "On selling day",
            '<p class="fs-say">Need more weeks of data</p>',
            h.para(words.weigh_ins_needed(a)),
        )
    days = words.days_to_sale(a)
    when = f"in {words.days_word(days)}" if days else "today"
    if p.rough:
        return h.section(
            "On selling day",
            f'<p class="fs-say fs-num">About {p.point_kg:.1f} kg</p>',
            h.para(f"That is {when}. It could be {words.rough_range(p)}."),
            h.para(words.ROUGH_ESTIMATE),
        )
    return h.section(
        "On selling day",
        f'<p class="fs-say fs-num">About {p.point_kg:.2f} kg</p>',
        h.para(f"That is {when}. It could be {p.lo_kg:.2f} to {p.hi_kg:.2f} kg."),
    )


def _workings(a: FlockAnalysis) -> list[str]:
    lines = [
        f"Week {int(r.week)}: {r.avg_weight_kg:.2f} kg, "
        f"{r.pct_of_standard:.0f}% of the breed target."
        for r in a.metrics[a.metrics["pct_of_standard"].notna()].itertuples()
    ]
    lines += [
        f"Week {w.week}: heaviest minus lightest is {w.spread_kg:.2f} kg, {w.pct_of_avg:.0f}% of "
        "the average. It uses only two birds, so it is a rough sign."
        for w in a.weight_spreads
    ]
    p = a.prediction
    if p is None:
        return [*lines, a.no_forecast_reason or ""]
    lines.append(words.method_in_words(a))
    range_note = "" if p.rough else "The range is a 90% prediction interval."
    lines.append(f"Method: {METHOD_LABELS[p.method]}. {range_note}")
    if p.used_fallback:
        lines.append(f"{METHOD_LABELS[p.requested_method]} was not used: {p.fallback_reason}")
    return [*lines, *p.notes]


def render(a: FlockAnalysis) -> None:
    row = words.latest_weighed(a)
    value, name = words.weight_row(a)
    st.html(h.page_top(art.SCALE, value, name, palette.WEIGHT))
    if row is None:
        st.html(h.todo("Weigh about 20 birds.", "Write down the average."))
        how_we_know(a, *_workings(a))
        return

    parts = growth_graph(a) + _selling_day(a)
    if a.weight_spreads:
        w = a.weight_spreads[-1]
        bird = art.bird(w.week * 7)
        parts += h.section("Small and big", h.three_birds(w.low_kg, w.avg_kg, w.high_kg, bird))
    small = a.breed_confirmed and words.size_verdict(row["pct_of_standard"]).tone is not Tone.GOOD
    parts += h.todo(
        "Check feed, water and warmth." if small else "Weigh them again next week.",
        "Make sure small birds can reach feed."
        if a.breed_confirmed
        else "Ask the seller which breed they are.",
    )
    st.html(parts)
    curve = h.image(svg.weight_chart(a), "Weight by age as a curve, next to the breed target")
    curve += h.curve_key(forecast=a.prediction is not None)
    how_we_know(a, *_workings(a), graph=h.section("The growth curve", curve))
