"""Shared by the screens: the growth graph and the closed "How we know" drawer."""

from __future__ import annotations

import streamlit as st

from flocksense.analysis import FlockAnalysis
from flocksense.ui import html as h
from flocksense.ui import lineup, words


def growth_graph(a: FlockAnalysis) -> str:
    """Weekly weights as bars against normal, or "" if nothing was weighed."""
    row = words.latest_weighed(a)
    if row is None:
        return ""
    return h.section(
        "How they are growing",
        h.growth_bars(lineup.build(a)),
        h.para("Taller than the grey is bigger than normal."),
        h.para(words.compared_with_normal(a, row["pct_of_standard"])),
    )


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
