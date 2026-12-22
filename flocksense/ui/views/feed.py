"""Explains feed used per kg of growth, and where extra feed went."""

from __future__ import annotations

import streamlit as st

from flocksense.alerts import AlertType
from flocksense.analysis import FlockAnalysis
from flocksense.schemas import DAYS_PER_WEEK
from flocksense.ui import html as h
from flocksense.ui import palette, words
from flocksense.ui.views.common import footer


def _bar(name: str, value: float, longest: float, colour: str) -> str:
    return (
        f'<div style="display:flex;align-items:center;gap:14px;font-size:17px">'
        f'<span style="width:92px;flex:none;font-weight:600">{name}</span>'
        f'<span style="flex:1;min-width:0"><span style="display:block;height:28px;'
        f'width:{value / longest * 100:.1f}%;background:{colour};border-radius:8px"></span></span>'
        f'<strong class="fs-num" style="flex:none;white-space:nowrap">{value:.2f} kg</strong></div>'
    )


def _where_it_started(a: FlockAnalysis) -> str:
    weeks = sorted({x.week for x in a.alerts if x.type is AlertType.FEED_EFFICIENCY})
    lines = []
    for week in weeks:
        row = a.metrics.loc[a.metrics["week"] == week].iloc[0]
        normal = words.expected_fcr(a, row["age_days"])
        lines.append(
            f"In week {week} the birds used {row['fcr']:.2f} kg of feed for each kg they grew. "
            f"Normal is about {normal:.2f} kg."
        )
    if not lines:
        return ""
    lines.append("Feed spilled on the floor or gone bad often causes this.")
    return h.card("<h2>Weeks that used too much feed</h2>", h.para(" ".join(lines)))


def render(a: FlockAnalysis) -> None:
    s = a.summary
    normal = None if s["fcr"] is None else words.expected_fcr(a, s["fcr_week"] * DAYS_PER_WEEK)
    if normal is None:
        st.html(
            h.explainer_top(
                "Feed",
                "Weigh a few birds to see how well they use feed.",
                f"Each bird has eaten {s['cum_feed_per_bird_kg']:.2f} kg of feed so far. "
                "With a weight we can tell how much of it turned into meat.",
            )
        )
        footer(a)
        return

    fcr = s["fcr"]
    verdict = words.feed_verdict(fcr, normal)
    longest = max(fcr, normal)
    st.html(
        h.explainer_top(
            "Feed",
            verdict.phrase,
            f"They need {fcr:.2f} kg of feed to grow 1 kg. Normal is about {normal:.2f} kg. "
            "Less is better, because feed costs money.",
        )
    )
    st.html(
        h.card(
            '<div class="fs-label"><span>Feed used to grow 1 kg of bird</span></div>',
            _bar("Your birds", fcr, longest, palette.BLUE),
            _bar("Normal", normal, longest, palette.BAR),
            h.para("Shorter bar is better: less feed for the same growth.", True),
        )
        + h.card(
            "<h2>In simple words</h2>",
            h.para(
                f"For every 1 kg your birds grew, they ate {fcr:.2f} kg of feed. Normal birds of "
                f"this age eat about {normal:.2f} kg."
            ),
            h.para(f"Each bird has eaten {s['cum_feed_per_bird_kg']:.2f} kg of feed so far."),
        )
        + _where_it_started(a)
        + h.steps(
            [
                "Raise feeders to the height of the birds' backs so they spill less.",
                "Throw out wet or mouldy feed and keep bags dry.",
                "Weigh the feed you give each week so the numbers stay right.",
            ]
        )
    )
    footer(a)
