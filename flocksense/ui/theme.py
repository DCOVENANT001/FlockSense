"""The app's look: one stylesheet injected once per run.

Colours and the Inter font are also set in ``.streamlit/config.toml`` so that
Streamlit's own widgets match. This file styles the custom cards and makes a
whole card tappable (see ``nav.tap_card``).
"""

from __future__ import annotations

import streamlit as st

from flocksense.ui import palette as p

_CSS = f"""
<style>
.block-container {{ padding-top: 4rem; padding-bottom: 4rem; }}
.fs-num {{ font-variant-numeric: tabular-nums; letter-spacing: -0.02em; }}

/* Header */
.fs-top {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
  gap: 12px; }}
.fs-brand {{ display: flex; align-items: center; gap: 10px; font-weight: 600; font-size: 17px; }}
.fs-pill {{ font-size: 13px; font-weight: 500; color: {p.MUTED}; background: {p.HAIRLINE};
  padding: 6px 12px; border-radius: 999px; }}
.fs-kicker {{ margin: 0; font-size: 15px; font-weight: 500; color: {p.MUTED}; }}
.fs-h1 {{ margin: 4px 0 0; font-size: clamp(32px, 7vw, 44px); line-height: 1.1; font-weight: 700;
  letter-spacing: -0.025em; color: {p.INK}; }}
.fs-lede {{ margin: 8px 0 0; font-size: 17px; line-height: 1.5; color: {p.BODY}; }}

/* Cards */
.fs-card {{ background: #FFFFFF; border-radius: 22px; padding: 24px; display: flex;
  flex-direction: column; gap: 12px; color: {p.INK}; transition: box-shadow .2s, transform .2s; }}
.fs-card h2 {{ margin: 0; font-size: 21px; font-weight: 700; letter-spacing: -0.01em; }}
.fs-card p {{ margin: 0; font-size: 16px; line-height: 1.55; color: {p.BODY}; }}
.fs-label {{ display: flex; justify-content: space-between; align-items: center; gap: 12px;
  font-size: 15px; font-weight: 600; color: {p.MUTED}; }}
.fs-more {{ font-size: 14px; font-weight: 500; color: {p.BLUE}; white-space: nowrap; }}
.fs-big {{ font-size: clamp(48px, 13vw, 72px); line-height: 1; font-weight: 700; }}
.fs-mid {{ font-size: 44px; line-height: 1; font-weight: 700; }}
.fs-unit {{ font-size: 22px; font-weight: 600; color: {p.MUTED}; margin-left: 6px; }}
.fs-small {{ font-size: 14px !important; color: {p.MUTED} !important; }}
.fs-stats {{ display: flex; flex-wrap: wrap; gap: 12px 28px; }}
.fs-stat {{ display: flex; flex-direction: column; gap: 2px; min-width: 120px; }}
.fs-stat b {{ font-size: 32px; font-weight: 700; }}
.fs-stat span {{ font-size: 14px; color: {p.MUTED}; }}
.fs-chart {{ width: 100%; height: auto; display: block; }}
.fs-legend {{ display: flex; flex-wrap: wrap; gap: 6px 16px; font-size: 13px; color: {p.BODY}; }}
.fs-legend span {{ display: inline-flex; align-items: center; gap: 6px; }}
.fs-legend i {{ display: inline-block; }}
.fs-logo {{ width: 28px; height: 28px; display: block; }}
@media (max-width: 480px) {{
  .fs-more-text {{ display: none; }}
  .fs-more {{ font-size: 22px; color: {p.NORMAL}; }}
}}
.fs-chip {{ align-self: flex-start; font-size: 13px; font-weight: 600; padding: 6px 10px;
  border-radius: 999px; }}
.fs-chip.good {{ color: {p.GREEN_TEXT}; background: {p.GREEN_BG}; }}
.fs-chip.watch {{ color: {p.AMBER_TEXT}; background: {p.AMBER_BG}; }}
.fs-chip.bad {{ color: {p.RED_TEXT}; background: {p.RED_BG}; }}
.fs-range {{ position: relative; height: 10px; background: #F0F0F3; border-radius: 999px;
  margin-top: 4px; }}
.fs-range i {{ position: absolute; top: 0; bottom: 0; background: #CDE3FB; border-radius: 999px; }}
.fs-range b {{ position: absolute; top: -4px; width: 18px; height: 18px; margin-left: -9px;
  border-radius: 999px; background: {p.BLUE}; border: 3px solid #FFFFFF; box-sizing: border-box; }}

/* Rows: "Things to check", week-by-week lists, "What you can do" */
.fs-row {{ display: flex; align-items: center; gap: 14px; padding: 12px 0; }}
.fs-row + .fs-row {{ border-top: 1px solid #F0F0F3; }}
.fs-row .fs-text {{ flex: 1; display: flex; flex-direction: column; gap: 2px; min-width: 0; }}
.fs-row strong {{ font-size: 15px; font-weight: 600; }}
.fs-row .fs-text span {{ font-size: 14px; line-height: 1.45; color: {p.BODY}; }}
.fs-dot {{ flex: none; width: 28px; height: 28px; border-radius: 999px; display: flex;
  align-items: center; justify-content: center; font-weight: 700; font-size: 15px; }}
.fs-dot.watch {{ background: {p.AMBER_BG}; color: {p.AMBER_TEXT}; }}
.fs-dot.bad {{ background: {p.RED_BG}; color: {p.RED_TEXT}; }}
.fs-dot.step {{ width: 24px; height: 24px; font-size: 13px; background: #E8F1FD; color: {p.BLUE}; }}
.fs-chev {{ flex: none; color: {p.NORMAL}; font-size: 22px; line-height: 1; }}
.fs-bar {{ position: relative; height: 12px; background: #F0F0F3; border-radius: 999px; }}
.fs-bar i {{ position: absolute; left: 0; top: 0; bottom: 0; border-radius: 999px; }}
.fs-bar u {{ position: absolute; top: -4px; bottom: -4px; width: 2px; background: {p.INK}; }}
.fs-h2 {{ margin: 12px 0 0; font-size: 22px; font-weight: 700; letter-spacing: -0.01em; }}
.fs-tight {{ padding: 8px 20px; }}
.fs-foot {{ font-size: 13px; line-height: 1.5; color: {p.MUTED}; margin: 0; }}

/* A tappable card: an invisible full-size button laid over the card. */
[class*="st-key-card_"] {{ position: relative; }}
[class*="st-key-tap_"] {{ position: absolute; inset: 0; z-index: 2; }}
[class*="st-key-tap_"] div, [class*="st-key-tap_"] button {{ width: 100%; height: 100%; }}
[class*="st-key-tap_"] button {{ opacity: 0; cursor: pointer; }}
[class*="st-key-card_"]:hover .fs-card {{ box-shadow: 0 6px 24px rgba(0,0,0,.08);
  transform: translateY(-2px); }}
[class*="st-key-card_"]:has(button:focus-visible) .fs-card {{ outline: 3px solid {p.BLUE};
  outline-offset: 3px; }}
.st-key-back button {{ padding-left: 0; color: {p.BLUE}; min-height: 44px; }}
.st-key-back button p {{ font-size: 17px; font-weight: 500; }}
</style>
"""


def apply() -> None:
    st.html(_CSS)
