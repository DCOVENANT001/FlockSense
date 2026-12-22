"""The home screen: the answer in a few big numbers. Every box opens its explanation."""

from __future__ import annotations

import streamlit as st

from flocksense.analysis import FlockAnalysis
from flocksense.ui import html as h
from flocksense.ui import svg, words
from flocksense.ui.nav import tap_card
from flocksense.ui.views.common import downloads, footer
from flocksense.ui.words import View


def _intro(a: FlockAnalysis) -> None:
    flock = a.flock
    st.html(
        f'<div><p class="fs-kicker">Week {a.summary["week"]} of {words.sale_week(a)} · '
        f"{flock.chicks_placed:,} chicks started on {words.day_month(flock.start_date)}</p>"
        f'<h1 class="fs-h1">{words.headline(a)}</h1>'
        f'<p class="fs-lede">Tap any box to see what it means.</p></div>'
    )


def _weight_card(a: FlockAnalysis) -> None:
    p = a.prediction
    days = words.days_to_sale(a)
    when = f"{days} days to go" if days else "Selling day is here"
    tap_card(
        "weight",
        h.card(
            h.label(f"Weight on selling day (day {p.target_age_days})"),
            f'<div><span class="fs-big fs-num">{p.point_kg:.2f} kg</span>'
            f'<span class="fs-unit">each</span></div>',
            h.range_bar(p.lo_kg, p.point_kg, p.hi_kg),
            h.para(f"Could be anywhere from {p.lo_kg:.2f} to {p.hi_kg:.2f} kg"),
            h.para(when, small=True),
        ),
        View.WEIGHT,
        "What the weight on selling day means",
    )


def _size_card(a: FlockAnalysis) -> None:
    row = words.latest_weighed(a)
    if row is None:
        body = [h.para("Weigh a few birds to compare their size with normal.")]
    else:
        verdict = words.size_verdict(row["pct_of_standard"])
        normal = a.standard.weight_at(row["age_days"])
        body = [
            f'<span class="fs-mid fs-num">{verdict.phrase}</span>',
            h.chip(verdict),
            h.para(
                f"Each bird weighs {row['avg_weight_kg']:.2f} kg now. "
                f"Normal for this age is {float(normal):.2f} kg."
                if int(row["week"]) == a.summary["week"]
                else f"In week {int(row['week'])} each bird weighed {row['avg_weight_kg']:.2f} kg. "
                f"Normal for that age is {float(normal):.2f} kg."
            ),
        ]
    tap_card(
        "size",
        h.card(
            h.label("Size compared with normal"),
            *body,
            h.legend(),
            h.image(svg.weight_chart(a), "Weight by age: your weigh-ins, the guess and normal"),
        ),
        View.SIZE,
        "What size compared with normal means",
    )


def _birds_card(a: FlockAnalysis) -> None:
    s = a.summary
    lost = a.flock.chicks_placed - s["birds_alive"]
    tap_card(
        "birds",
        h.card(
            h.label("Birds"),
            '<div class="fs-stats">'
            + h.stat(f"{s['birds_alive']:,}", "Alive", f"out of {a.flock.chicks_placed:,}")
            + h.stat(f"{lost:,}", "Died", words.per_hundred(s["cum_mortality_pct"]))
            + "</div>",
            h.image(svg.deaths_chart(a), "Birds that died each week"),
            h.para("Orange weeks had more deaths than usual.", small=True),
        ),
        View.BIRDS,
        "What the bird numbers mean",
    )


def _feed_card(a: FlockAnalysis) -> None:
    s = a.summary
    fcr = "—" if s["fcr"] is None else f"{s['fcr']:.2f} kg"
    tap_card(
        "feed",
        h.card(
            h.label("Feed"),
            '<div class="fs-stats">'
            + h.stat(fcr, "To grow 1 kg of bird", "less is better")
            + h.stat(f"{s['cum_feed_per_bird_kg']:.2f} kg", "Eaten so far", "by each bird")
            + "</div>",
        ),
        View.FEED,
        "What the feed numbers mean",
    )


def _checks(a: FlockAnalysis) -> None:
    rows = words.checks(a)
    st.html('<h2 class="fs-h2">Things to check</h2>')
    if not rows:
        st.html(h.card(h.para("Nothing right now. Deaths, size and feed are all within limits.")))
        return
    for i, check in enumerate(rows):
        tap_card(f"check_{i}", h.check_row(check), check.view, check.title)


def render(a: FlockAnalysis) -> None:
    _intro(a)
    _weight_card(a)
    _size_card(a)
    _birds_card(a)
    _feed_card(a)
    _checks(a)
    downloads(a)
    footer(a)
