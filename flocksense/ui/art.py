"""The drawings: a bird that grows with the flock, and one icon per subject.

Flat shapes, no text, so they read at a glance in any language.
"""

from __future__ import annotations

import re

from flocksense.ui.palette import INK

_NS = 'xmlns="http://www.w3.org/2000/svg"'
_RED, _BEAK, _LEG = "#E2402F", "#F39A1E", "#E08A17"
CHICK_UNTIL_DAY = 13  # drawn as a yellow chick up to here, then as a white broiler

_LEGS = (
    f'<g stroke="{_LEG}" stroke-width="6" stroke-linecap="round" fill="none">'
    '<path d="M92 142V170M80 172H102M118 140V170M106 172H128"/></g>'
)
_CHICK = (
    f'<svg {_NS} viewBox="0 0 200 176">{_LEGS}'
    '<path d="M38 96C30 90 24 82 22 72C34 72 44 76 52 82Z" fill="#F2B91C"/>'
    '<ellipse cx="96" cy="106" rx="56" ry="44" fill="#FFD03B"/>'
    '<circle cx="136" cy="62" r="36" fill="#FFD03B"/>'
    f'<path d="M168 56L190 64L168 74Z" fill="{_BEAK}"/>'
    f'<circle cx="148" cy="56" r="5" fill="{INK}"/>'
    '<path d="M62 100C76 90 104 92 114 106C106 126 80 130 66 118C58 112 56 106 62 100Z" '
    'fill="#F2B91C"/></svg>'
)
_BROILER = (
    f'<svg {_NS} viewBox="0 0 200 176">{_LEGS}'
    '<path d="M134 22C124 10 136 0 143 10C145 -3 159 -1 158 10C167 4 176 14 167 26Z" '
    f'fill="{_RED}"/>'
    f'<ellipse cx="169" cy="66" rx="7" ry="12" fill="{_RED}"/>'
    f'<path d="M170 38L192 47L170 57Z" fill="{_BEAK}"/>'
    '<path d="M34 92C28 74 18 60 8 52C30 48 48 56 62 66C84 64 106 58 116 42C120 26 134 16 150 18'
    "C168 20 176 34 174 50C172 62 170 74 170 90C170 126 142 150 104 150C64 150 40 124 34 92Z"
    '" fill="#FFFFFF"/>'
    f'<circle cx="155" cy="40" r="5" fill="{INK}"/>'
    '<path d="M66 92C82 82 114 84 126 98C120 124 90 130 72 118C62 110 60 98 66 92Z" '
    'fill="#DDE5E0"/></svg>'
)


def bird(age_days: int) -> str:
    """A yellow chick when young, a white broiler later."""
    return _CHICK if age_days <= CHICK_UNTIL_DAY else _BROILER


def shadow(age_days: int) -> str:
    """The same bird as a plain dark shape: a week that has not happened yet."""
    return re.sub(r'(fill|stroke)="#[0-9A-F]{6}"', r'\1="#06402A"', bird(age_days))


def _icon(body: str) -> str:
    return (
        f'<svg {_NS} viewBox="0 0 48 48" fill="none" stroke="{INK}" stroke-width="3.2" '
        f'stroke-linecap="round" stroke-linejoin="round">{body}</svg>'
    )


# A hanging scale, a calendar, a hen's head, a feed sack.
SCALE = _icon(
    '<path d="M24 5v6"/><circle cx="24" cy="21" r="10"/><path d="M24 21l4-5"/>'
    '<path d="M24 31v4M10 35h28l-4 8H14z"/>'
)
CALENDAR = _icon(
    '<rect x="8" y="11" width="32" height="30" rx="6"/><path d="M8 20h32M17 6v9M31 6v9"/>'
    '<path d="M18 31l4 4 8-9"/>'
)
HEN = _icon(
    '<path d="M16 42c0-8-3-12-3-19a11 11 0 0 1 22 0l7 4-7 3c0 6 3 8 3 12"/>'
    '<path d="M17 12c-3-5 3-8 5-4 1-5 7-4 7 0 4-2 6 3 3 5"/><path d="M27 21v.1"/>'
)
SACK = _icon(
    '<path d="M16 13c-6 6-8 13-8 19 0 8 4 11 16 11s16-3 16-11c0-6-2-13-8-19"/>'
    '<path d="M14 5l4 8h12l4-8c-6 3-14 3-20 0z"/><path d="M24 23v10M20 27l4-4 4 4"/>'
)
