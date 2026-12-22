"""FlockSense Streamlit app.

Run locally:  streamlit run app.py

This file only wires the page together; the work happens in ``flocksense``.
Screens: a home dashboard, and one plain-words explanation per card
(``flocksense/ui/views``). The current screen is kept in the URL (``?view=``).
"""

from __future__ import annotations

import streamlit as st

from flocksense.ui import controls, nav, theme
from flocksense.ui.views import RENDERERS

st.set_page_config(page_title="FlockSense", page_icon="🐔", layout="centered")
theme.apply()

view = nav.current_view()
analysis = controls.choose_flock()
if view is not nav.View.HOME:
    nav.back_link()
RENDERERS[view](analysis)
