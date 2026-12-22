"""Explains birds alive, birds that died, and which weeks were flagged."""

from __future__ import annotations

import streamlit as st

from flocksense.alerts import AlertType
from flocksense.analysis import FlockAnalysis
from flocksense.ui import html as h
from flocksense.ui import palette, words
from flocksense.ui.views.common import footer


def _week_rows(a: FlockAnalysis, flagged: set[int]) -> str:
    tallest = max(int(a.metrics["deaths"].max()), 1)
    rows = []
    for r in a.metrics.itertuples():
        colour = palette.ORANGE if r.week in flagged else palette.BAR
        width = max(r.deaths / tallest * 100, 2)
        rows.append(
            f'<div class="fs-row"><strong style="width:64px;flex:none">Week {r.week}</strong>'
            f'<span style="flex:1;min-width:0;display:flex;align-items:center;gap:10px">'
            f'<span style="flex:1;max-width:140px"><span style="display:block;height:12px;'
            f'width:{width:.0f}%;border-radius:999px;background:{colour}"></span></span>'
            f'<span class="fs-num">{r.deaths} died</span></span>'
            f'<span class="fs-small fs-num">{r.birds_alive:,} left</span></div>'
        )
    return "".join(rows)


def _flagged_sentence(flagged: list[int]) -> str:
    if not flagged:
        return "No week has had more deaths than usual."
    names = " and ".join(f"week {w}" for w in flagged)
    verb, pronoun = ("was", "it is") if len(flagged) == 1 else ("were", "they are")
    return f"{names.capitalize()} {verb} higher than we like, so {pronoun} flagged."


def render(a: FlockAnalysis) -> None:
    s, placed = a.summary, a.flock.chicks_placed
    lost = placed - s["birds_alive"]
    flagged = sorted({x.week for x in a.alerts if x.type is AlertType.MORTALITY_SPIKE})
    st.html(
        h.explainer_top(
            "Birds alive and birds that died",
            f"{s['birds_alive']:,} of your {placed:,} birds are alive.",
            f"{lost:,} have died in {s['week']} weeks. That is "
            f"{words.per_hundred(s['cum_mortality_pct'])} birds.",
        )
    )
    st.html(
        h.card(
            "<h2>Week by week</h2>",
            f"<div>{_week_rows(a, set(flagged))}</div>",
            h.para("Orange means more deaths than usual for that week.", True),
        )
        + h.card(
            "<h2>Is this bad?</h2>",
            h.para(
                "Losing a few birds is normal. What matters is spotting a jump early. "
                + _flagged_sentence(flagged)
            ),
            h.para(
                "Losses in the first week are often about the chicks themselves or brooding: "
                "warmth, water and first feed. A jump later on is more often heat or sickness."
            ),
        )
        + h.steps(
            [
                "Walk the house and look for sick or slow birds.",
                "Check that the house is not too hot and that air moves well.",
                "Make sure every drinker and feeder works and is clean.",
                "If deaths keep rising next week, call your vet.",
            ]
        )
    )
    footer(a)
