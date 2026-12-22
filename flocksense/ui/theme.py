"""The app's look: one stylesheet injected once per run.

The rule for every screen: one message, few words, big numbers. Colours and the
font are also set in ``.streamlit/config.toml`` so Streamlit's own widgets match.
"""

from __future__ import annotations

import streamlit as st

from flocksense.ui import palette as p

_CSS = f"""
<style>
header[data-testid="stHeader"] {{ display: none; }}
.block-container {{ max-width: 480px; padding: 14px 16px 40px; }}
.block-container [data-testid="stVerticalBlock"] {{ gap: 10px; }}
.fs-num {{ font-variant-numeric: tabular-nums; }}

/* Home */
.fs-top {{ display: flex; justify-content: space-between; align-items: baseline; padding: 0 4px;
  font-size: 19px; color: {p.INK}; }}
.fs-top b {{ font-weight: 700; }}
.fs-top span {{ color: {p.MUTED}; font-size: 17px; }}
.fs-hero {{ position: relative; height: 356px; border-radius: 32px; overflow: hidden;
  padding: 26px 24px; box-sizing: border-box; color: #FFFFFF; }}
.fs-hero.good {{ background: {p.GOOD}; }}
.fs-hero.watch {{ background: {p.WATCH}; }}
.fs-hero.bad {{ background: {p.BAD}; }}
.fs-hero h1 {{ margin: 0; padding: 0; color: #FFFFFF; font-size: 37px; line-height: 1.04;
  font-weight: 800; letter-spacing: -0.025em; text-wrap: balance; }}
.fs-hero p {{ margin: 10px 0 0; font-size: 18px; line-height: 1.35; }}
.fs-ground {{ position: absolute; left: 0; right: 0; bottom: 0; height: 58px;
  background: rgba(0,0,0,.2); }}
.fs-bird {{ position: absolute; right: 16px; bottom: 30px; }}
.fs-dots {{ position: absolute; left: 24px; bottom: 24px; display: flex; gap: 7px; }}
.fs-dots i {{ width: 11px; height: 11px; border-radius: 50%; background: rgba(255,255,255,.32); }}
.fs-dots i.on {{ background: #FFFFFF; }}
.fs-row {{ display: grid; grid-template-columns: 46px auto 1fr; align-items: center; gap: 0 14px;
  min-height: 84px; box-sizing: border-box; padding: 12px 20px; border-radius: 26px;
  color: {p.INK}; }}
.fs-row .fs-icon {{ width: 44px; height: 44px; }}
.fs-row b {{ font-size: 33px; font-weight: 800; letter-spacing: -0.02em; white-space: nowrap; }}
.fs-row span {{ font-size: 17px; line-height: 1.2; text-align: right; }}

/* Subject pages */
.fs-page {{ border-radius: 32px; padding: 24px; color: {p.INK}; }}
.fs-page .fs-icon {{ width: 48px; height: 48px; display: block; }}
.fs-page h1 {{ margin: 14px 0 0; padding: 0; font-size: 60px; line-height: 1; font-weight: 800;
  letter-spacing: -0.035em; }}
.fs-page p {{ margin: 8px 0 0; font-size: 20px; line-height: 1.3; }}
.fs-sec {{ padding: 18px 4px 4px; color: {p.INK}; }}
.fs-sec h2 {{ margin: 0 0 10px; padding: 0; font-size: 24px; font-weight: 700;
  letter-spacing: -0.015em; }}
.fs-sec p {{ margin: 8px 0 0; font-size: 17px; line-height: 1.45; }}
.fs-sec .fs-say {{ font-size: 40px; line-height: 1.05; font-weight: 800; margin: 0;
  letter-spacing: -0.025em; }}
.fs-chart {{ width: 100%; height: auto; display: block; }}
.fs-key {{ display: flex; flex-wrap: wrap; gap: 4px 18px; margin-top: 8px; font-size: 15px; }}
.fs-key span {{ display: inline-flex; align-items: center; gap: 7px; }}
.fs-key i {{ width: 20px; }}
.fs-todo {{ margin: 0; padding: 0; list-style: none; counter-reset: n; }}
.fs-todo li {{ counter-increment: n; display: flex; align-items: center; gap: 14px;
  margin: 0 !important; padding: 9px 0 !important; font-size: 18px; line-height: 1.3; }}
.fs-todo li::before {{ content: counter(n); flex: none; width: 36px; height: 36px; display: grid;
  place-items: center; border-radius: 50%; background: {p.INK}; color: #FFFFFF; font-weight: 700; }}
.fs-list {{ margin: 0; padding-left: 18px; font-size: 16px; line-height: 1.45; color: {p.INK}; }}
.fs-list li {{ margin: 0 0 7px; }}
.fs-three {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; align-items: end;
  text-align: center; background: {p.GOOD}; color: #FFFFFF; border-radius: 26px;
  padding: 18px 12px; }}
.fs-three img {{ display: block; margin: 0 auto 8px; }}
.fs-three b, .fs-three span {{ display: block; }}
.fs-three b {{ font-size: 19px; }}
.fs-three span {{ font-size: 15px; }}
.fs-bar {{ display: grid; grid-template-columns: 1fr auto; font-size: 17px; margin-top: 10px; }}
.fs-bar i {{ grid-column: 1 / -1; height: 26px; border-radius: 9px; margin-top: 5px; }}

/* A tappable block: an invisible full-size button laid over it. */
[class*="st-key-card_"] {{ position: relative; }}
[class*="st-key-tap_"] {{ position: absolute; inset: 0; z-index: 2; }}
[class*="st-key-tap_"] div, [class*="st-key-tap_"] button {{ width: 100%; height: 100%; }}
[class*="st-key-tap_"] button {{ opacity: 0; cursor: pointer; }}
[class*="st-key-card_"]:active .fs-row, [class*="st-key-card_"]:active .fs-hero
  {{ transform: scale(.985); }}
[class*="st-key-card_"]:has(button:focus-visible) {{ outline: 3px solid {p.INK};
  outline-offset: 3px; border-radius: 28px; }}
.st-key-back button {{ min-height: 48px; padding: 0 4px; color: {p.INK}; }}
.st-key-back button p {{ font-size: 19px; font-weight: 700; }}
.st-key-more {{ margin-top: 14px; }}
[data-testid="stExpander"] details {{ border: 0; background: transparent; }}
</style>
"""


def apply() -> None:
    st.html(_CSS)
