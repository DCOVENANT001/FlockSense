"""Birds: how many are alive, and when the others died."""

from __future__ import annotations

import streamlit as st

from flocksense.alerts import AlertType
from flocksense.analysis import FlockAnalysis
from flocksense.ui import art, palette, svg, words
from flocksense.ui import html as h
from flocksense.ui.views.common import how_we_know


def _workings(a: FlockAnalysis) -> list[str]:
    s, at_most = a.summary, " at most" if a.weeks_without_deaths else ""
    noted = a.flock.weekly[a.flock.weekly["notes"].notna()]
    return [
        f"{a.flock.chicks_placed:,} chicks on day 0, {s['birds_alive']:,} alive{at_most}: "
        f"{100 - s['cum_mortality_pct']:.0f}%{at_most}.",
        *(f"Week {r.week} note: {r.notes}" for r in noted.itertuples()),
    ]


def render(a: FlockAnalysis) -> None:
    s = a.summary
    missing = words.missing_deaths(a)
    value, _ = words.birds_row(a)
    lost = a.flock.chicks_placed - s["birds_alive"]
    most = "At most. " if missing else ""
    st.html(
        h.page_top(
            art.HEN,
            value,
            f"{most}{lost:,} of {a.flock.chicks_placed:,} have died.",
            palette.BIRDS,
        )
    )
    flagged = any(x.type is AlertType.MORTALITY_SPIKE for x in a.alerts)
    says = " ".join(x for x in (missing, "Orange means too many." if flagged else "") if x)
    st.html(
        h.section(
            "Died each week",
            h.image(svg.deaths_chart(a), "Birds that died each week"),
            h.para(says) if says else "",
        )
        + h.todo(
            f"Count week {a.weeks_without_deaths[-1]} deaths."
            if missing
            else "Count dead birds every day.",
            "Check heat, water and feed.",
            "Still dying? Call a vet.",
        )
    )
    how_we_know(a, *_workings(a))
