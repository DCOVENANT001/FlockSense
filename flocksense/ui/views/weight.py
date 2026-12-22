"""Explains the sale-weight guess and why it is a range."""

from __future__ import annotations

import streamlit as st

from flocksense.analysis import FlockAnalysis
from flocksense.predict import METHOD_LABELS
from flocksense.ui import html as h
from flocksense.ui import words
from flocksense.ui.views.common import footer


def _compare_with_normal(a: FlockAnalysis) -> str:
    p, standard = a.prediction, a.standard
    if not standard.min_age <= p.target_age_days <= standard.max_age:
        return ""
    normal = float(standard.weight_at(p.target_age_days))
    diff = (p.point_kg / normal - 1) * 100
    where = "about normal" if abs(diff) < 2 else ("above normal" if diff > 0 else "below normal")
    return (
        f" Normal for this breed on day {p.target_age_days} is about {normal:.2f} kg, "
        f"so {p.point_kg:.2f} kg is {where}."
    )


def _for_experts(a: FlockAnalysis) -> None:
    p = a.prediction
    with st.expander("Details for experts"):
        st.markdown(
            f"Method: **{METHOD_LABELS[p.method]}**, using {p.n_points_used} weighing(s) up to "
            f"week {p.cutoff_week}. The range is a 90% prediction interval."
        )
        if p.used_fallback:
            st.markdown(f"{METHOD_LABELS[p.requested_method]} was not used: {p.fallback_reason}")
        for note in p.notes:
            st.caption(note)


def render(a: FlockAnalysis) -> None:
    p = a.prediction
    days = words.days_to_sale(a)
    when = f"That is on day {p.target_age_days}, in {days} days." if days else "It is selling day."
    st.html(
        h.explainer_top(
            "Weight on selling day",
            f"Each bird should weigh about {p.point_kg:.2f} kg when you sell.",
            f"{when} It could be a little lower or higher: anywhere from {p.lo_kg:.2f} "
            f"to {p.hi_kg:.2f} kg.",
        )
    )
    st.html(
        h.card(
            '<div class="fs-label"><span>Weight of one bird on selling day</span></div>',
            f'<div><span class="fs-big fs-num">{p.point_kg:.2f} kg</span>'
            f'<span class="fs-unit">best guess</span></div>',
            h.range_bar(p.lo_kg, p.point_kg, p.hi_kg),
            f'<div class="fs-label fs-num"><span>{p.lo_kg:.2f} kg · low end</span>'
            f"<span>{p.hi_kg:.2f} kg · high end</span></div>",
        )
    )
    fallback = (
        " The growth-curve method could not be used for this flock yet, so we used this one."
        if p.used_fallback
        else ""
    )
    st.html(
        h.card(
            "<h2>Why is there a range?</h2>",
            h.para(
                "Nobody can know the exact weight early. Birds can eat less on hot days, or get "
                "sick. So we give a best guess and a low-to-high range."
            ),
            h.para("Most of the time, the real weight lands inside the blue part."),
        )
        + h.card(
            "<h2>How we worked it out</h2>",
            h.para(words.method_in_words(a) + fallback + _compare_with_normal(a)),
        )
        + h.steps(
            [
                "Keep weighing a few birds every week. Each weigh-in makes the guess better.",
                f"Use the low end ({p.lo_kg:.2f} kg) when you plan money with a buyer, so you "
                "are not caught short.",
                "If the guess drops from one week to the next, look at feed, water and heat first.",
            ]
        )
    )
    _for_experts(a)
    footer(a)
