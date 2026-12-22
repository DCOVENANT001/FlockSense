"""The top of every screen: the FlockSense header and the "Change flock or data" panel.

Shown on every screen (not only home) because Streamlit forgets a widget's
value when it is not drawn; keeping them drawn keeps the chosen flock and any
uploaded files while the farmer taps between pages.
"""

from __future__ import annotations

import streamlit as st

from flocksense.analysis import FlockAnalysis, analyse_flock
from flocksense.config import get_settings
from flocksense.dataset import FlockData
from flocksense.predict import METHOD_LABELS, Method
from flocksense.ui import data_sources
from flocksense.ui.html import esc, image

_LOGO = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 28 28">'
    '<rect width="28" height="28" rx="8" fill="#1D1D1F"/>'
    '<path d="M8 17c0-4 3-7 7-7 2 0 3 1 4 2l-2 1c2 0 3 1 3 3 0 3-3 5-6 5s-6-1-6-4z" '
    'fill="#FFFFFF"/></svg>'
)


def _header(flock: FlockData | None) -> str:
    if flock is None:
        pill = ""
    elif flock.is_synthetic:
        pill = '<span class="fs-pill">Practice data · synthetic, not a real farm</span>'
    else:
        pill = f'<span class="fs-pill">Flock {esc(flock.flock_id)}</span>'
    logo = image(_LOGO, "", cls="fs-logo")
    return f'<div class="fs-top"><span class="fs-brand">{logo}FlockSense</span>{pill}</div>'


def _expert_settings(flock: FlockData) -> tuple[int, Method]:
    st.caption("For experts")
    col1, col2 = st.columns(2)
    cutoff = (
        col1.slider("Use records up to week", 1, flock.n_weeks, flock.n_weeks)
        if flock.n_weeks > 1
        else 1
    )
    methods = list(Method)
    method = col2.selectbox(
        "How to guess the sale weight",
        methods,
        index=methods.index(Method(get_settings().defaults.app_method)),
        format_func=lambda m: METHOD_LABELS[m],
        help="The default had the smallest errors when tested on past flocks.",
    )
    return cutoff, method


def choose_flock() -> FlockAnalysis:
    """Draw the header and the data panel; stop the run until a flock is ready."""
    header = st.empty()
    header.html(_header(None))
    still_choosing = st.session_state.get("source", data_sources.DEMO) != data_sources.DEMO
    with st.expander("Change flock or data", expanded=still_choosing):
        source = st.radio(
            "Where is your data?", data_sources.available_sources(), horizontal=True, key="source"
        )
        dataset = data_sources.load_source(source)
        if dataset is None or len(dataset) == 0:
            st.stop()
        flock = dataset.flock(st.selectbox("Flock", dataset.flock_ids))
        if flock.n_weeks == 0:
            st.info("This flock has no weekly records yet. Add at least one week.")
            st.stop()
        cutoff, method = _expert_settings(flock)
    header.html(_header(flock))
    return analyse_flock(flock, cutoff, method, calibration=data_sources.calibration())
