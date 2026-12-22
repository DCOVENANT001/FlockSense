"""Explains how big the birds are compared with normal, week by week."""

from __future__ import annotations

import streamlit as st

from flocksense.analysis import FlockAnalysis
from flocksense.ui import html as h
from flocksense.ui import palette, svg, words
from flocksense.ui.views.common import footer
from flocksense.ui.words import Tone

_SCALE_MAX = 115  # % of normal at the right-hand end of each bar


def _week_bar(week: int, kg: float, normal: float, pct: float) -> str:
    colour = palette.BLUE if pct >= 100 else palette.NORMAL
    width = min(pct, _SCALE_MAX) / _SCALE_MAX * 100
    mark = 100 / _SCALE_MAX * 100
    return (
        f'<div style="display:flex;flex-direction:column;gap:6px;padding:6px 0">'
        f'<div class="fs-label" style="color:{palette.INK};font-weight:500">'
        f"<strong>Week {week}</strong>"
        f'<span class="fs-num" style="color:{palette.BODY}">{kg:.2f} kg · normal {normal:.2f} kg'
        f"</span></div>"
        f'<div class="fs-bar"><i style="width:{width:.1f}%;background:{colour}"></i>'
        f'<u style="left:{mark:.1f}%"></u></div>'
        f'<span class="fs-small fs-num">{pct:.0f}% of normal</span></div>'
    )


_ADVICE = {
    Tone.GOOD: [
        "Keep doing what you are doing.",
        "Weigh the same way each week: same day, same time, before feeding, birds from "
        "different corners of the house.",
        "If the number falls under 95% of normal, check feed and water first.",
    ],
    Tone.WATCH: [
        "Check that every bird can reach feed and water easily.",
        "Check the house temperature, especially for young chicks.",
        "Weigh again next week to see if they catch up.",
    ],
    Tone.BAD: [
        "Check feed: is there enough, and is it the right feed for their age?",
        "Check water: every drinker working and clean.",
        "Check warmth and how crowded the house is.",
        "If they do not catch up next week, ask your vet or feed supplier.",
    ],
}


def render(a: FlockAnalysis) -> None:
    row = words.latest_weighed(a)
    if row is None:
        st.html(
            h.explainer_top(
                "Size compared with normal",
                "Weigh a few birds to see how big they are.",
                "Once you add a weight for a week, we compare it with normal for this breed.",
            )
        )
        footer(a)
        return

    verdict = words.size_verdict(row["pct_of_standard"])
    normal_now = float(a.standard.weight_at(row["age_days"]))
    if verdict.phrase == "About normal":
        title = "Your birds are about normal size for their age."
    else:
        title = f"Your birds are {verdict.phrase} than normal for their age."
    st.html(
        h.explainer_top(
            "Size compared with normal",
            title,
            f"Each bird weighed {row['avg_weight_kg']:.2f} kg in week {int(row['week'])}. "
            f"A normal bird of this breed at that age weighs about {normal_now:.2f} kg.",
        )
    )

    weighed = a.metrics[a.metrics["pct_of_standard"].notna()]
    bars = "".join(
        _week_bar(
            int(r.week), r.avg_weight_kg, float(a.standard.weight_at(r.age_days)), r.pct_of_standard
        )
        for r in weighed.itertuples()
    )
    first = weighed.iloc[0]
    trend = (
        f"In week {int(first['week'])} your birds were {first['pct_of_standard']:.0f}% of normal. "
        f"In week {int(row['week'])} they were {row['pct_of_standard']:.0f}%."
        if len(weighed) > 1
        else ""
    )
    st.html(
        h.card(
            "<h2>Week by week</h2>",
            h.para("The black line is normal for the breed. Past the line means bigger.", True),
            f"<div>{bars}</div>",
        )
        + h.card(
            "<h2>Where they are heading</h2>",
            h.legend(),
            h.image(svg.weight_chart(a), "Weight by age: your weigh-ins, the guess and normal"),
        )
        + (h.card("<h2>What this tells you</h2>", h.para(trend)) if trend else "")
        + h.steps(_ADVICE[verdict.tone])
    )
    footer(a)
