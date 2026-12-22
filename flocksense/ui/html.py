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


def top_bar(name: str, week: int, subtitle: str) -> str:
    return (
        f'<div class="fs-top"><b>{esc(name)}</b><span>Week {week}</span></div>'
        f'<p class="fs-sub">{esc(subtitle)}</p>'
    )


def footer(built_by: str, method: str, links: dict[str, str]) -> str:
    """Who made this and how it works. ``links`` maps a name to its web address."""
    anchors = "".join(
        f'<a href="{esc(url)}" target="_blank" rel="noopener">{esc(name)}</a>'
        for name, url in links.items()
    )
    return (
        f'<footer class="fs-foot"><p><b>{esc(built_by)}</b>{anchors}</p>'
        f"<p>{esc(method)}</p></footer>"
    )


def hero(lead: str, value: str, change: str, target: str, steps: list[Step]) -> str:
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
        f'<p class="fs-up">{esc(change)}</p><p class="fs-target">{esc(target)}</p>'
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
        f'<table class="fs-weeks fs-num"><thead><tr>{head}</tr></thead>'
        f"<tbody>{body}</tbody></table>"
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


def growth_bars(steps: list[Step]) -> str:
    """One bar per week: the birds in front, the breed target in grey behind.

    Taller than the grey is ahead, shorter is behind; no axis to read.
    """
    top = max(max(s.kg or 0, s.normal_kg) for s in steps) * 1.12  # room for the numbers
    columns = ""
    for s in steps:
        ahead = s.stage is Stage.AHEAD
        text, height = s.weight, s.kg or s.normal_kg
        if not text and not ahead:
            text = "not weighed"
        bar = f'<i class="mine" style="height:{s.kg / top:.1%}"></i>' if s.kg else ""
        columns += (
            f'<div class="{s.stage.value}"><div class="plot">'
            f'<i class="normal" style="height:{s.normal_kg / top:.1%}"></i>{bar}'
            f'<b class="{"" if s.kg else "none"}" style="bottom:{height / top:.1%}">{esc(text)}</b>'
            f"</div><span>{esc(s.label)}</span></div>"
        )
    mine = [("mine", "Your birds, kg")]
    if any(s.stage is Stage.AHEAD and s.kg for s in steps):
        mine.append(("expected", "Expected"))
    key = "".join(
        f'<span><i class="{cls}"></i>{name}</span>'
        for cls, name in [*mine, ("normal", "Breed target for that age")]
    )
    said = ", ".join(f"{s.label}: {s.weight} kg" for s in steps if s.kg)
    return (
        f'<div class="fs-bars fs-num" role="img" aria-label="{esc(said)}">{columns}</div>'
        f'<div class="fs-key">{key}</div>'
    )


def curve_key(forecast: bool) -> str:
    """Key for the weight curve, drawn with CSS so it needs no SVG."""
    items = [(f"border-top:4px solid {palette.GOOD}", "Your birds")]
    if forecast:
        items.append((f"border-top:4px solid {palette.FORECAST}", "Next weeks"))
    items.append((f"border-top:3px dashed {palette.GUIDE}", "Breed target"))
    spans = "".join(f'<span><i style="{style}"></i>{name}</span>' for style, name in items)
    return f'<div class="fs-key">{spans}</div>'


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
