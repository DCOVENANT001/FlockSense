"""Moving between the home screen and the explanation pages.

The current screen lives in the URL (``?view=weight``), so a page can be
bookmarked or shared, and the browser keeps it on refresh. Switching screens
is a normal Streamlit rerun, so uploaded files and settings are kept.
"""

from __future__ import annotations

import streamlit as st

from flocksense.ui.words import View

__all__ = ["View", "back_link", "current_view", "go_to", "tap_card"]


def current_view() -> View:
    value = st.query_params.get("view", View.HOME.value)
    return View(value) if value in View._value2member_map_ else View.HOME


def go_to(view: View) -> None:
    if view is View.HOME:
        st.query_params.pop("view", None)
    else:
        st.query_params["view"] = view.value


def tap_card(key: str, html: str, view: View, label: str) -> None:
    """Show ``html`` as a card that opens ``view`` when tapped anywhere.

    A real (invisible) button covers the card, so it works with touch, mouse,
    keyboard and screen readers; ``label`` is what a screen reader announces.
    """
    with st.container(key=f"card_{key}"):
        st.html(html)
        st.button(label, key=f"tap_{key}", on_click=go_to, args=(view,))


def back_link() -> None:
    st.button("‹ Back to my flock", key="back", type="tertiary", on_click=go_to, args=(View.HOME,))
