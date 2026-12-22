"""Small HTML building blocks for the cards. Pure functions returning strings.

Anything that may come from a user's file (flock names, notes) goes through
``esc`` so it is shown as text, never run as markup.
"""

from __future__ import annotations

import base64
from html import escape as esc

from flocksense.ui import palette
from flocksense.ui.words import Check, Tone, Verdict


def card(*parts: str, cls: str = "") -> str:
    return f'<div class="fs-card {cls}">{"".join(parts)}</div>'


def label(text: str) -> str:
    """A card's title with a "What this means ›" cue (just "›" on narrow phones)."""
    return (
        f'<div class="fs-label"><span>{esc(text)}</span><span class="fs-more">'
        '<span class="fs-more-text">What this means </span>›</span></div>'
    )


def image(svg_markup: str, alt: str, cls: str = "fs-chart") -> str:
    """An SVG as an ``<img>`` (``st.html`` removes inline SVG but keeps images)."""
    data = base64.b64encode(svg_markup.encode()).decode()
    return f'<img class="{cls}" alt="{esc(alt)}" src="data:image/svg+xml;base64,{data}">'


def para(text: str, small: bool = False) -> str:
    return f'<p class="{"fs-small" if small else ""}">{text}</p>'


def chip(verdict: Verdict) -> str:
    return f'<span class="fs-chip {verdict.tone.value}">{esc(verdict.chip)}</span>'


def stat(value: str, name: str, note: str) -> str:
    return (
        f'<div class="fs-stat"><span>{esc(name)}</span><b class="fs-num">{value}</b>'
        f"<span>{esc(note)}</span></div>"
    )


def range_bar(lo: float, point: float, hi: float) -> str:
    """A track with the likely range shaded and a dot at the best guess."""
    pad = max((hi - lo) * 0.35, 0.05)
    start, span = lo - pad, (hi - lo) + 2 * pad

    def pct(value: float) -> float:
        return (value - start) / span * 100

    return (
        f'<div class="fs-range" aria-hidden="true"><i style="left:{pct(lo):.1f}%;'
        f'width:{pct(hi) - pct(lo):.1f}%"></i><b style="left:{pct(point):.1f}%"></b></div>'
    )


def legend() -> str:
    """Key for the weight chart, drawn with CSS so it needs no SVG."""
    return (
        f'<div class="fs-legend" aria-hidden="true">'
        f'<span><i style="width:10px;height:10px;border-radius:99px;background:{palette.BLUE}">'
        "</i>Your weigh-ins</span>"
        f'<span><i style="width:18px;border-top:3px solid {palette.ORANGE}"></i>'
        "Where they are heading</span>"
        f'<span><i style="width:18px;border-top:2px dashed {palette.NORMAL}"></i>Normal</span>'
        "</div>"
    )


def check_row(check: Check) -> str:
    tone = Tone.BAD if check.urgent else Tone.WATCH
    return card(
        f'<div class="fs-row"><span class="fs-dot {tone.value}">!</span>'
        f'<span class="fs-text"><strong>{esc(check.title)}</strong>'
        f"<span>{esc(check.detail)}</span></span>"
        f'<span class="fs-chev" aria-hidden="true">›</span></div>',
        cls="fs-tight",
    )


def steps(items: list[str]) -> str:
    rows = "".join(
        f'<div class="fs-row"><span class="fs-dot step">{i}</span>'
        f'<span class="fs-text"><span style="font-size:16px;color:{palette.INK}">{text}</span>'
        f"</span></div>"
        for i, text in enumerate(items, 1)
    )
    return card("<h2>What you can do</h2>", f"<div>{rows}</div>")


def explainer_top(kicker: str, headline: str, lede: str) -> str:
    return (
        f'<div><p class="fs-kicker">{esc(kicker)}</p><h1 class="fs-h1">{headline}</h1>'
        f'<p class="fs-lede">{lede}</p></div>'
    )
