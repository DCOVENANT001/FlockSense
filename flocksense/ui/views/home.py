"""Home: how the birds are growing, then selling day, birds and feed."""

from __future__ import annotations

import streamlit as st

from flocksense.analysis import FlockAnalysis
from flocksense.ui import art, lineup, palette, words
from flocksense.ui import html as h
from flocksense.ui.nav import tap_card
from flocksense.ui.words import View


def render(a: FlockAnalysis) -> None:
    st.html(h.top_bar(words.farm_title(a), a.summary["week"]))
    warning = words.warning(a)
    if warning:
        tap_card("warning", h.warning(warning), warning.view, warning.title)

    # Side by side on a laptop; Streamlit stacks the columns on a phone.
    main, side = st.columns([1.75, 1], gap="small")
    with main:
        lead, value, change = words.growth(a)
        panel = h.hero(lead, value, change, lineup.build(a))
        tap_card("weight", panel, View.WEIGHT, f"{lead} {value}. {change}")
    with side:
        _tile("sale", View.WEIGHT, art.CALENDAR, "Selling day", words.sale_tile(a), palette.WEIGHT)
        _tile("birds", View.BIRDS, art.HEN, "Birds alive", words.birds_tile(a), palette.BIRDS)
        _tile("feed", View.FEED, art.SACK, "Feed eaten", words.feed_tile(a), palette.FEED)


def _tile(
    key: str, view: View, icon: str, name: str, value_and_note: tuple[str, str], colour: str
) -> None:
    value, note = value_and_note
    tap_card(key, h.tile(icon, name, value, note, colour), view, f"{name}: {value} {note}")
