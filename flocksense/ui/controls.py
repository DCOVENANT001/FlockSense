"""The closed "Settings" sheet at the bottom of every screen: whose birds, the weeks, save, experts.

It is drawn on every screen (closed) because Streamlit forgets a widget's value
when it is not drawn; that keeps the chosen flock and uploads between pages.
"""

from __future__ import annotations

import streamlit as st
from streamlit.delta_generator import DeltaGenerator

from flocksense.analysis import FlockAnalysis, analyse_flock
from flocksense.config import get_settings
from flocksense.dataset import Dataset, FlockData
from flocksense.predict import METHOD_LABELS, Method
from flocksense.report import report_csv, report_pdf
from flocksense.ui import data_sources, words
from flocksense.ui import html as h


def _flock_names(dataset: Dataset, source: str) -> dict[str, str]:
    """What to call each flock on screen. Practice flocks are simply numbered."""
    if source == data_sources.DEMO:
        return {fid: f"Practice flock {n}" for n, fid in enumerate(dataset.flock_ids, start=1)}
    names = {}
    for n, flock in enumerate(dataset, start=1):
        names[flock.flock_id] = (
            f"{flock.farm_name}, flock {n}" if flock.farm_name else flock.flock_id
        )
    return names


def _pick_flock(dataset: Dataset, source: str) -> FlockData:
    """Ask which flock only when there is a choice to make."""
    ids = dataset.flock_ids
    if len(ids) == 1:
        return dataset.flock(ids[0])
    names = _flock_names(dataset, source)
    return dataset.flock(st.selectbox("Which flock?", ids, format_func=names.get))


def _forecast_settings(flock: FlockData) -> tuple[int, Method]:
    cutoff = (
        st.slider("Use records up to week", 1, flock.n_weeks, flock.n_weeks)
        if flock.n_weeks > 1
        else 1
    )
    methods = list(Method)
    method = st.selectbox(
        "How to work out the selling weight",
        methods,
        index=methods.index(Method(get_settings().defaults.app_method)),
        format_func=lambda m: METHOD_LABELS[m],
        help="The default had the smallest errors when tested on past flocks.",
    )
    return cutoff, method


def _downloads(a: FlockAnalysis) -> None:
    stem = f"flocksense_{a.flock.flock_id}" + ("_SYNTHETIC" if a.flock.is_synthetic else "")
    left, right = st.columns(2, gap="small")
    left.download_button(
        "Save report", report_pdf(a), f"{stem}.pdf", "application/pdf", width="stretch"
    )
    right.download_button("Save numbers", report_csv(a), f"{stem}.csv", "text/csv", width="stretch")


def choose_flock(panel: DeltaGenerator) -> FlockAnalysis:
    """Draw the panel inside ``panel``; stop the run until a flock is ready."""
    sources = data_sources.available_sources()
    needs_input = (data_sources.UPLOAD, data_sources.MANUAL)
    still_choosing = st.session_state.get("source", sources[0]) in needs_input
    with panel.container(key="settings"), st.expander("Settings", expanded=still_choosing):
        source = st.radio("Whose birds?", sources, key="source", horizontal=True)
        if source == data_sources.DEMO:
            st.caption("Made-up (synthetic) flocks to try the app with.")
        dataset = data_sources.load_source(source)
        if dataset is None or len(dataset) == 0:
            st.stop()
        flock = _pick_flock(dataset, source)
        if flock.n_weeks == 0:
            st.info("This flock has no weekly records yet. Add at least one week.")
            st.stop()
        weeks = st.container()  # shown above the expert part, filled once the numbers are ready
        with st.expander("For experts"):
            cutoff, method = _forecast_settings(flock)
        analysis = analyse_flock(flock, cutoff, method, calibration=data_sources.calibration())
        with weeks:
            st.html(h.week_table(words.week_rows(analysis), words.feed_heading(analysis)))
            _downloads(analysis)
    return analysis
