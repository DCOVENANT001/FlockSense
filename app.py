"""FlockSense Streamlit app.

Run locally:  streamlit run app.py

This file only wires the page together; the work happens in ``flocksense``.
Screens: a dashboard led by growth, and one short page each for weight, birds and feed
(``flocksense/ui/views``). The current screen is kept in the URL (``?view=``).
"""

from __future__ import annotations

import streamlit as st

from flocksense.ui import controls, nav, theme
from flocksense.ui.views import RENDERERS

st.set_page_config(page_title="FlockSense", page_icon="🐔", layout="wide")
theme.apply()

view = nav.current_view()
screen, panel = st.container(), st.container()  # the panel is drawn first but shown last
with screen, st.spinner("Getting your birds…"):
    analysis = controls.choose_flock(panel)
with screen.container(key="home" if view is nav.View.HOME else "page"):
    if view is not nav.View.HOME:
        theme.hide_flock_panel()
        nav.back_link()
    RENDERERS[view](analysis)
