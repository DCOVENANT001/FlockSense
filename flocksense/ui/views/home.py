"""Home: the birds' growth and three tiles, then the growth graph and weekly records."""

from __future__ import annotations

import streamlit as st

from flocksense.analysis import FlockAnalysis
from flocksense.report import report_csv, report_pdf
from flocksense.ui import art, lineup, palette, words
from flocksense.ui import html as h
from flocksense.ui.nav import tap_card
from flocksense.ui.views.common import growth_graph
from flocksense.ui.words import View


def render(a: FlockAnalysis) -> None:
    st.html(h.top_bar(words.farm_title(a), a.summary["week"], words.subtitle(a)))
    warning = words.warning(a)
    if warning:
        tap_card("warning", h.warning(warning), warning.view, warning.title)

    # Side by side on a laptop; Streamlit stacks the columns on a phone.
    main, side = st.columns([1.75, 1], gap="small")
    with main:
        lead, value, change = words.growth(a)
        target = words.compared_with_target(a)
        panel = h.hero(lead, value, change, target, lineup.build(a))
        tap_card("weight", panel, View.WEIGHT, f"{lead} {value}. {change}. {target}")
    with side:
        _tile("sale", View.WEIGHT, art.CALENDAR, "Selling day", words.sale_tile(a), palette.WEIGHT)
        _tile("birds", View.BIRDS, art.HEN, "Birds alive", words.birds_tile(a), palette.BIRDS)
        _tile("feed", View.FEED, art.SACK, "Feed eaten", words.feed_tile(a), palette.FEED)

    left, right = st.columns(2, gap="medium")
    left.html(
        growth_graph(a) or h.section("How they are growing", h.para("Weigh the birds to see this."))
    )
    with right:
        weeks = h.week_table(words.week_rows(a), words.feed_heading(a))
        st.html(h.section("Week by week", weeks))
        _save_buttons(a)


def _save_buttons(a: FlockAnalysis) -> None:
    stem = f"flocksense_{a.flock.flock_id}" + ("_SYNTHETIC" if a.flock.is_synthetic else "")
    left, right = st.columns(2, gap="small")
    left.download_button(
        "Save report", report_pdf(a), f"{stem}.pdf", "application/pdf", width="stretch"
    )
    right.download_button("Save numbers", report_csv(a), f"{stem}.csv", "text/csv", width="stretch")


def _tile(
    key: str, view: View, icon: str, name: str, value_and_note: tuple[str, str], colour: str
) -> None:
    value, note = value_and_note
    tap_card(key, h.tile(icon, name, value, note, colour), view, f"{name}: {value} {note}")
