"""The quiet "More" panel at the bottom of every screen: change flock, downloads, settings.

It is drawn on every screen (closed) because Streamlit forgets a widget's value
when it is not drawn; that keeps the chosen flock and uploads between pages.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st
from streamlit.delta_generator import DeltaGenerator

from flocksense.analysis import FlockAnalysis, analyse_flock
from flocksense.config import get_settings
from flocksense.dataset import FlockData
from flocksense.predict import METHOD_LABELS, Method
from flocksense.report import report_csv, report_pdf
from flocksense.ui import data_sources
from flocksense.ui.words import NOT_RECORDED


def _forecast_settings(flock: FlockData) -> tuple[int, Method]:
    st.caption("For experts")
    cutoff = (
        st.slider("Use records up to week", 1, flock.n_weeks, flock.n_weeks)
        if flock.n_weeks > 1
        else 1
    )
    methods = list(Method)
    method = st.selectbox(
        "How to guess the selling weight",
        methods,
        index=methods.index(Method(get_settings().defaults.app_method)),
        format_func=lambda m: METHOD_LABELS[m],
        help="The default had the smallest errors when tested on past flocks.",
    )
    return cutoff, method


def _numbers_table(a: FlockAnalysis) -> pd.DataFrame:
    """The weekly metrics, with the farmer's own blank cells spelled out."""
    table = a.metrics.round(3)
    for column in ("deaths", "avg_weight_kg", "feed_kg"):
        if table[column].isna().any():
            table[column] = [NOT_RECORDED if pd.isna(v) else str(v) for v in table[column]]
    return table


def _downloads(a: FlockAnalysis) -> None:
    stem = f"flocksense_{a.flock.flock_id}" + ("_SYNTHETIC" if a.flock.is_synthetic else "")
    st.download_button(
        "Download report (PDF)", report_pdf(a), f"{stem}.pdf", "application/pdf", width="stretch"
    )
    st.download_button(
        "Download numbers (CSV)", report_csv(a), f"{stem}.csv", "text/csv", width="stretch"
    )
    st.dataframe(_numbers_table(a), hide_index=True, width="stretch")


def choose_flock(panel: DeltaGenerator) -> FlockAnalysis:
    """Draw the panel inside ``panel``; stop the run until a flock is ready."""
    sources = data_sources.available_sources()
    default = data_sources.default_source(sources)
    needs_input = (data_sources.UPLOAD, data_sources.MANUAL)
    still_choosing = st.session_state.get("source", default) in needs_input
    with panel.container(key="more"), st.expander("More", expanded=still_choosing):
        source = st.radio("Whose birds?", sources, index=sources.index(default), key="source")
        dataset = data_sources.load_source(source)
        if dataset is None or len(dataset) == 0:
            st.stop()
        flock = dataset.flock(st.selectbox("Flock", dataset.flock_ids))
        if flock.n_weeks == 0:
            st.info("This flock has no weekly records yet. Add at least one week.")
            st.stop()
        cutoff, method = _forecast_settings(flock)
        analysis = analyse_flock(flock, cutoff, method, calibration=data_sources.calibration())
        _downloads(analysis)
    return analysis
