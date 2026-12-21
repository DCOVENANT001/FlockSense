"""FlockSense Streamlit app.

Run locally:  streamlit run app.py

This file only wires the page together; the work happens in ``flocksense``.
"""

from __future__ import annotations

import streamlit as st

from flocksense.analysis import analyse_flock
from flocksense.config import get_settings
from flocksense.predict import METHOD_LABELS, Method
from flocksense.ui import data_sources, sections

st.set_page_config(page_title="FlockSense", page_icon="🐔", layout="centered")

st.title("🐔 FlockSense")
st.caption(
    "Weekly broiler records → performance, breed benchmark, sale-weight forecast and early "
    "warnings."
)

source = st.radio("Data", data_sources.available_sources(), horizontal=True)
dataset = data_sources.load_source(source)
if dataset is None or len(dataset) == 0:
    st.stop()

flock_id = st.selectbox("Flock", dataset.flock_ids)
flock = dataset.flock(flock_id)
if flock.n_weeks == 0:
    st.info("This flock has no weekly records yet. Add at least one week to see the analysis.")
    st.stop()

col1, col2 = st.columns(2)
cutoff = (
    col1.slider("Forecast using records up to week", 1, flock.n_weeks, flock.n_weeks)
    if flock.n_weeks > 1
    else 1
)
method = col2.selectbox(
    "Forecast method",
    list(Method),
    index=list(Method).index(Method(get_settings().defaults.app_method)),
    format_func=lambda m: METHOD_LABELS[m],
    help="The default is the method with the best backtest results.",
)

analysis = analyse_flock(flock, cutoff, method, calibration=data_sources.calibration())

sections.banners(analysis)
sections.headline_cards(analysis)
sections.forecast_details(analysis)
sections.charts(analysis)
sections.alerts_panel(analysis)
sections.downloads(analysis)
sections.weekly_table(analysis)
