"""Shared by the subject pages: the closed "How we know" drawer."""

from __future__ import annotations

import streamlit as st

from flocksense.analysis import FlockAnalysis
from flocksense.ui import html as h
from flocksense.ui import words


def how_we_know(a: FlockAnalysis, *workings: str) -> None:
    """The sums, assumptions and doubts behind the page, for anyone who asks."""
    with st.expander("How we know"):
        if workings:
            st.html(h.bullets([w for w in workings if w]))
        assumed = words.assumptions(a)
        if assumed:
            st.html(h.section("What we assumed", h.bullets(assumed)))
        if a.flock.data_notes:
            st.html(h.section("Notes on these records", h.para(a.flock.data_notes)))
