"""Choosing whose birds to show (top of home) and the model choices (bottom of home).

Both are drawn on every screen because Streamlit forgets a widget's value when it is
not drawn; ``theme.hide_choices`` keeps them out of sight on the inside pages.
"""

from __future__ import annotations

import streamlit as st
from streamlit.delta_generator import DeltaGenerator

from flocksense.analysis import FlockAnalysis, analyse_flock
from flocksense.config import get_settings
from flocksense.dataset import Dataset, FlockData
from flocksense.predict import METHOD_LABELS, Method
from flocksense.ui import data_sources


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


def choose_flock(panel: DeltaGenerator, experts: DeltaGenerator) -> FlockAnalysis:
    """Draw the choices in the two places given; stop the run until a flock is ready."""
    sources = data_sources.available_sources()
    with panel.container(key="flock_panel"):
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
    with experts.container(key="expert_panel"), st.expander("For experts"):
        cutoff, method = _forecast_settings(flock)
    return analyse_flock(flock, cutoff, method, calibration=data_sources.calibration())
