"""Small HTML building blocks. Pure functions returning strings.

Anything that may come from a user's file (farm names, notes) goes through
``esc`` so it is shown as text, never run as markup.
"""

from __future__ import annotations

import base64
from html import escape as esc

from flocksense.ui import art, palette
from flocksense.ui.lineup import Stage, Step
from flocksense.ui.words import NOT_RECORDED, Problem, WeekRow


def image(svg_markup: str, alt: str = "", cls: str = "fs-chart", style: str = "") -> str:
    """An SVG as an ``<img>`` (``st.html`` removes inline SVG but keeps images)."""
    data = base64.b64encode(svg_markup.encode()).decode()
    return (
        f'<img class="{cls}" alt="{esc(alt)}" style="{style}" '
        f'src="data:image/svg+xml;base64,{data}">'
    )


def top_bar(name: str, week: int) -> str:
    return f'<div class="fs-top"><b>{esc(name)}</b><span>Week {week}</span></div>'


def hero(lead: str, value: str, change: str, steps: list[Step]) -> str:
    """The main panel: today's weight above the flock's life, chick to selling day."""
    birds = ""
    for step in steps:
        draw = art.shadow if step.stage is Stage.AHEAD else art.bird
        birds += (
            f'<div class="{step.stage.value}" style="flex-grow:{step.size:.3f}">'
            f"<b>{esc(step.weight)}</b>{image(draw(step.age_days), cls='')}"
            f"<span>{esc(step.label).replace('Wk ', '<em>Wk </em>')}</span></div>"
        )
    return (
        f'<div class="fs-hero"><p>{esc(lead)}</p><h1 class="fs-num">{esc(value)}</h1>'
        f'<p class="fs-up">{esc(change)}</p>'
        f'<div class="fs-line fs-num">{birds}</div></div>'
    )


def warning(w: Problem) -> str:
    return f'<div class="fs-warn {w.tone.value}"><b>{esc(w.title)}</b> {esc(w.line)}</div>'


def tile(icon: str, name: str, value: str, note: str, colour: str) -> str:
    """One home tile: what it is, the number, and a few words."""
    return (
        f'<div class="fs-tile" style="background:{colour}">{image(icon, cls="fs-icon")}'
        f'<span class="fs-name">{esc(name)}</span><b class="fs-num">{esc(value)}</b>'
        f'<span class="fs-note">{esc(note)}</span></div>'
    )


def page_top(icon: str, value: str, name: str, colour: str) -> str:
    """The coloured panel at the top of a subject's page."""
    return (
        f'<div class="fs-page" style="background:{colour}">{image(icon, cls="fs-icon")}'
        f'<h1 class="fs-num">{esc(value)}</h1><p>{esc(name)}</p></div>'
    )


def week_table(rows: list[WeekRow], feed_heading: str) -> str:
    """The farmer's records, one line per week, with every gap named as a gap."""

    def cell(value: str) -> str:
        return f"<td>{esc(value)}</td>" if value else f'<td class="gap">{NOT_RECORDED}</td>'

    head = "".join(
        f'<th scope="col">{n}</th>' for n in ("Week", "Weight", feed_heading, "Died", "Alive")
    )
    body = "".join(
        f'<tr><th scope="row">{r.week}</th>'
        f"{''.join(cell(v) for v in (r.weight, r.feed, r.died, r.alive))}</tr>"
        for r in rows
    )
    return (
        '<div class="fs-weeks"><h2>Week by week</h2><table class="fs-num">'
        f"<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>"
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
