"""Home: one message, one picture, three numbers. It fits a phone without scrolling."""

from __future__ import annotations

import streamlit as st

from flocksense.analysis import FlockAnalysis
from flocksense.ui import art, palette, words
from flocksense.ui import html as h
from flocksense.ui.nav import tap_card
from flocksense.ui.words import View


def render(a: FlockAnalysis) -> None:
    s, flock = a.summary, a.flock
    age = int(a.metrics["age_days"].iloc[-1])
    status = words.status(a)

    st.html(h.top_bar(words.farm_title(a), s["week"]))
    tap_card(
        "status",
        h.hero(
            status,
            s["week"],
            words.sale_week(a),
            art.bird(age),
            art.growth_scale(age, flock.target_sale_age_days),
        ),
        status.view,
        f"{status.title} {status.line}",
    )
    for view, (icon, value, name, colour) in _rows(a).items():
        tap_card(view.value, h.row(icon, value, name, colour), view, f"{value} {name}")


def _rows(a: FlockAnalysis) -> dict[View, tuple[str, str, str, str]]:
    return {
        View.WEIGHT: (art.SCALE, *words.weight_row(a), palette.WEIGHT),
        View.BIRDS: (art.HEN, *words.birds_row(a), palette.BIRDS),
        View.FEED: (art.SACK, *words.feed_row(a), palette.FEED),
    }
