"""Small HTML building blocks. Pure functions returning strings.

Anything that may come from a user's file (farm names, notes) goes through
``esc`` so it is shown as text, never run as markup.
"""

from __future__ import annotations

import base64
from html import escape as esc

from flocksense.ui import palette
from flocksense.ui.words import Status


def image(svg_markup: str, alt: str = "", cls: str = "fs-chart", style: str = "") -> str:
    """An SVG as an ``<img>`` (``st.html`` removes inline SVG but keeps images)."""
    data = base64.b64encode(svg_markup.encode()).decode()
    return (
        f'<img class="{cls}" alt="{esc(alt)}" style="{style}" '
        f'src="data:image/svg+xml;base64,{data}">'
    )


def top_bar(name: str, week: int) -> str:
    return f'<div class="fs-top"><b>{esc(name)}</b><span>Week {week}</span></div>'


def hero(status: Status, week: int, sale_week: int, bird: str, scale: float) -> str:
    """The big panel: one sentence, one line, the bird, and how far along the flock is."""
    dots = "".join(
        '<i class="on"></i>' if w <= week else "<i></i>" for w in range(1, sale_week + 1)
    )
    return (
        f'<div class="fs-hero {status.tone.value}"><h1>{esc(status.title)}</h1>'
        f"<p>{esc(status.line)}</p>"
        f'<div class="fs-ground"></div>'
        f"{image(bird, cls='fs-bird', style=f'width:{scale * 62:.0f}%')}"
        f'<div class="fs-dots" role="img" aria-label="Week {week} of {sale_week}">{dots}</div>'
        "</div>"
    )


def row(icon: str, value: str, name: str, colour: str) -> str:
    """One home row: icon, big number, a few words."""
    return (
        f'<div class="fs-row" style="background:{colour}">{image(icon, cls="fs-icon")}'
        f'<b class="fs-num">{esc(value)}</b><span>{esc(name)}</span></div>'
    )


def page_top(icon: str, value: str, name: str, colour: str) -> str:
    """The coloured panel at the top of a subject's page."""
    return (
        f'<div class="fs-page" style="background:{colour}">{image(icon, cls="fs-icon")}'
        f'<h1 class="fs-num">{esc(value)}</h1><p>{esc(name)}</p></div>'
    )


def section(title: str, *parts: str) -> str:
    return f'<section class="fs-sec"><h2>{esc(title)}</h2>{"".join(parts)}</section>'


def para(text: str) -> str:
    return f"<p>{esc(text)}</p>"


def bullets(items: list[str]) -> str:
    return f'<ul class="fs-list">{"".join(f"<li>{esc(i)}</li>" for i in items)}</ul>'


def todo(*items: str) -> str:
    """What to do, as a short numbered list."""
    lines = "".join(f"<li>{esc(i)}</li>" for i in items)
    return f'<section class="fs-sec"><h2>Do this</h2><ol class="fs-todo">{lines}</ol></section>'


def key(forecast: bool) -> str:
    """Key for the weight chart, drawn with CSS so it needs no SVG."""

    def item(style: str, name: str) -> str:
        return f'<span><i style="{style}"></i>{name}</span>'

    heading = item(f"border-top:4px solid {palette.FORECAST}", "Next weeks") if forecast else ""
    return (
        f'<div class="fs-key">{item(f"border-top:4px solid {palette.GOOD}", "Your birds")}'
        f"{heading}{item(f'border-top:3px dashed {palette.GUIDE}', 'Normal')}</div>"
    )


def three_birds(low: float, avg: float, high: float, bird: str) -> str:
    """Lightest, average and heaviest bird, drawn to scale by weight."""
    cells = "".join(
        f"<div>{image(bird, cls='', style=f'width:{100 * (value / high) ** (1 / 3):.0f}%')}"
        f'<b class="fs-num">{value:.2f} kg</b><span>{name}</span></div>'
        for value, name in ((low, "Lightest"), (avg, "Average"), (high, "Heaviest"))
    )
    return f'<div class="fs-three">{cells}</div>'


def bar(name: str, value: float, longest: float, colour: str) -> str:
    return (
        f'<div class="fs-bar"><span>{esc(name)}</span><b class="fs-num">{value:.2f} kg</b>'
        f'<i style="width:{value / longest * 100:.0f}%;background:{colour}"></i></div>'
    )
