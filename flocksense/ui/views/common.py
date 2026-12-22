"""Shared by the screens: the growth graph and the closed "How we know" drawer."""

from __future__ import annotations

import streamlit as st

from flocksense.analysis import FlockAnalysis
from flocksense.ui import html as h
from flocksense.ui import lineup, words


def growth_graph(a: FlockAnalysis) -> str:
    """Weekly weights as bars against the breed target, or "" if nothing was weighed."""
    if words.latest_weighed(a) is None:
        return ""
    lines = ["Taller than the grey is bigger than the target."]
    if not a.breed_confirmed:
        lines.append(f"{words.REFERENCE_ONLY}.")
    if a.prediction and a.prediction.rough:
        lines.append(f"Selling weight: {words.ROUGH_ESTIMATE[0].lower()}{words.ROUGH_ESTIMATE[1:]}")
    bars = h.growth_bars(lineup.build(a))
    return h.section("How they are growing", bars, *map(h.para, lines))


def how_we_know(a: FlockAnalysis, *workings: str, graph: str = "") -> None:
    """The sums, assumptions and doubts behind the page, for anyone who asks."""
    with st.expander("How we know"):
        if graph:
            st.html(graph)
        if workings:
            st.html(h.bullets([w for w in workings if w]))
        assumed = words.assumptions(a)
        if assumed:
            st.html(h.section("What we assumed", h.bullets(assumed)))
        if a.flock.data_notes:
            st.html(h.section("Notes on these records", h.para(a.flock.data_notes)))
