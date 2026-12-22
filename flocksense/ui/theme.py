"""The app's look: one stylesheet injected once per run.

The rule for every screen: growth first, few words, big numbers. Colours and the
font are also set in ``.streamlit/config.toml`` so Streamlit's own widgets match.
"""

from __future__ import annotations

import streamlit as st

from flocksense.ui import palette as p

_CSS = f"""
<style>
header[data-testid="stHeader"] {{ display: none; }}
.block-container {{ max-width: 1120px; padding: 14px 16px 40px; }}
.block-container [data-testid="stVerticalBlock"] {{ gap: 10px; }}
.fs-num {{ font-variant-numeric: tabular-nums; }}

/* Home. Phone first; the wide layout is in the media query below. */
.fs-top {{ display: flex; justify-content: space-between; align-items: baseline; padding: 0 4px;
  font-size: 20px; color: {p.INK}; }}
.fs-top b {{ font-weight: 700; }}
.fs-top span {{ color: {p.MUTED}; font-size: 17px; }}
.fs-sub {{ margin: 0; padding: 0 4px; font-size: 15px; line-height: 1.4; color: {p.MUTED}; }}
.fs-hero {{ position: relative; height: 372px; border-radius: 30px; overflow: hidden;
  padding: 22px 22px; box-sizing: border-box; color: #FFFFFF;
  background: linear-gradient({p.PASTURE} calc(100% - 62px), {p.GOOD} calc(100% - 62px)); }}
.fs-hero p {{ margin: 0; font-size: 18px; line-height: 1.3; }}
.fs-hero h1 {{ margin: 2px 0 4px; padding: 0; color: #FFFFFF; font-size: 68px; line-height: 1;
  font-weight: 800; letter-spacing: -0.04em; }}
.fs-hero .fs-up {{ color: {p.WEIGHT}; font-weight: 700; font-size: 19px; }}
.fs-hero .fs-target {{ margin-top: 4px; font-size: 16px; }}
.fs-line {{ position: absolute; left: 14px; right: 14px; bottom: 12px; display: flex;
  align-items: flex-end; gap: 5px; text-align: center; }}
.fs-line div {{ flex: 1 1 0; min-width: 0; }}
.fs-line img {{ display: block; width: 100%; }}
.fs-line b, .fs-line span {{ display: block; font-size: 13px; white-space: nowrap; }}
.fs-line b {{ font-weight: 700; margin-bottom: 4px; }}
.fs-line span {{ margin-top: 12px; line-height: 20px; }}
.fs-line em {{ display: none; font-style: normal; }}
.fs-line .now b {{ color: {p.WEIGHT}; font-size: 16px; }}
.fs-line .now span {{ background: {p.WEIGHT}; color: {p.INK}; font-weight: 700;
  border-radius: 10px; }}
.fs-warn {{ border-radius: 20px; padding: 13px 20px; color: #FFFFFF; font-size: 17px;
  line-height: 1.35; background: {p.WATCH}; }}
.fs-warn.bad {{ background: {p.BAD}; }}
.fs-tile {{ display: grid; grid-template-columns: 42px auto minmax(0, 1fr); gap: 0 14px;
  align-items: center; min-height: 84px; box-sizing: border-box; padding: 11px 18px;
  border-radius: 24px; color: {p.INK}; }}
.fs-tile .fs-icon {{ width: 40px; height: 40px; grid-row: 1 / 3; }}
.fs-name {{ font-size: 16px; line-height: 1.2; align-self: end; white-space: nowrap; }}
.fs-tile b {{ grid-column: 2; font-size: 31px; line-height: 1.1; font-weight: 800;
  letter-spacing: -0.025em; white-space: nowrap; align-self: start; }}
.fs-note {{ grid-column: 3; grid-row: 1 / 3; font-size: 15px; line-height: 1.25;
  text-align: right; }}
@media (min-width: 641px) {{
  .block-container {{ padding-top: 22px; }}
  .fs-top {{ font-size: 26px; }}
  .fs-top span {{ font-size: 19px; }}
  .fs-hero {{ height: 440px; padding: 28px 34px; }}
  .fs-hero p {{ font-size: 21px; }}
  .fs-hero h1 {{ font-size: 88px; }}
  .fs-hero .fs-up {{ font-size: 23px; }}
  .fs-hero .fs-target {{ font-size: 19px; }}
  .fs-sub {{ font-size: 17px; }}
  .fs-line {{ left: 28px; right: 28px; gap: 12px; }}
  .fs-line b, .fs-line span {{ font-size: 16px; }}
  .fs-line em {{ display: inline; }}
  .fs-line .now b {{ font-size: 21px; }}
  .fs-tile {{ height: 140px; padding: 16px 24px; column-gap: 20px;
    grid-template-columns: 52px minmax(0, 1fr); align-content: center; }}
  .fs-tile .fs-icon {{ width: 52px; height: 52px; grid-row: 1 / 4; }}
  .fs-tile b {{ font-size: 40px; }}
  .fs-note {{ grid-column: 2; grid-row: 3; text-align: left; font-size: 16px; }}
}}

/* Subject pages */
.st-key-page {{ max-width: 560px; margin: 0 auto; }}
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
.fs-bars {{ display: flex; gap: 6px; text-align: center; }}
.fs-bars > div {{ flex: 1; min-width: 0; }}
.fs-bars .plot {{ position: relative; height: 230px; border-bottom: 2px solid {p.INK}; }}
.fs-bars i {{ position: absolute; bottom: 0; border-radius: 8px 8px 0 0; }}
.fs-bars .normal {{ left: 0; right: 0; background: {p.NORMAL}; }}
.fs-bars .mine {{ left: 20%; right: 20%; background: {p.PASTURE}; }}
.fs-bars .ahead .mine {{ background: {p.FORECAST}; }}
.fs-bars b {{ position: absolute; left: 0; right: 0; padding-bottom: 4px; font-size: 18px;
  line-height: 1.1; font-weight: 800; }}
.fs-bars b.none {{ font-size: 13px; font-weight: 500; color: {p.MUTED}; }}
.fs-bars .ahead b.none {{ font-size: 20px; font-weight: 800; }}
.fs-bars span {{ display: block; margin-top: 8px; font-size: 15px; line-height: 24px; }}
.fs-bars .now span {{ background: {p.WEIGHT}; border-radius: 12px; font-weight: 700; }}
.fs-key i.mine, .fs-key i.expected, .fs-key i.normal {{ width: 16px; height: 16px;
  border-radius: 5px; background: {p.PASTURE}; }}
.fs-key i.expected {{ background: {p.FORECAST}; }}
.fs-key i.normal {{ background: {p.NORMAL}; }}
.fs-key {{ display: flex; flex-wrap: wrap; gap: 4px 18px; margin-top: 12px; font-size: 15px; }}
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

.fs-foot {{ margin-top: 28px; padding: 18px 4px 0; border-top: 1px solid {p.HAIRLINE};
  font-size: 15px; line-height: 1.45; color: {p.MUTED}; }}
.fs-foot p {{ margin: 0 0 6px; }}
.fs-foot b {{ color: {p.INK}; font-weight: 600; margin-right: 14px; }}
.fs-foot a {{ display: inline-block; padding: 8px 14px 8px 0; color: {p.GOOD}; font-weight: 700; }}

/* A tappable block: an invisible full-size button laid over it. */
[class*="st-key-card_"] {{ position: relative; }}
[class*="st-key-tap_"] {{ position: absolute; inset: 0; z-index: 2; }}
[class*="st-key-tap_"] div, [class*="st-key-tap_"] button {{ width: 100%; height: 100%; }}
[class*="st-key-tap_"] button {{ opacity: 0; cursor: pointer; }}
[class*="st-key-card_"]:active .fs-tile, [class*="st-key-card_"]:active .fs-hero
  {{ transform: scale(.985); }}
[class*="st-key-card_"]:has(button:focus-visible) {{ outline: 3px solid {p.INK};
  outline-offset: 3px; border-radius: 28px; }}
.st-key-back button {{ min-height: 48px; padding: 0 4px; color: {p.INK}; }}
.st-key-back button p {{ font-size: 19px; font-weight: 700; }}

/* Fold-out parts: a plain line of text, no box. */
[data-testid="stExpander"] details {{ border: 0; background: transparent; }}
[data-testid="stExpander"] summary {{ background: transparent !important;
  border: 0 !important; min-height: 44px; }}
[data-testid="stExpander"] summary p {{ font-size: 17px; font-weight: 600; }}

[data-testid="stExpanderDetails"] {{ border: 0 !important; }}

/* Whose birds: a narrow column, with soft grey only on what you can touch. */
.st-key-flock_panel {{ max-width: 560px; margin: 0 0 8px; }}
.st-key-expert_panel {{ max-width: 560px; margin-top: 20px; }}
.block-container .st-key-flock_panel {{ gap: 16px; }}
.st-key-expert_panel [data-testid="stExpander"] summary,
.st-key-expert_panel [data-testid="stExpanderDetails"] {{ padding-left: 0; padding-right: 0; }}
[class*="_panel"] [data-testid="stWidgetLabel"] p {{ font-size: 17px; font-weight: 600; }}
[class*="_panel"] [data-testid="stSelectbox"] [role="group"],
[data-testid="stDownloadButton"] button {{ min-height: 50px; border: 0;
  border-radius: 14px; background: {p.TOUCH}; }}
[class*="_panel"] [data-testid="stSelectbox"] input {{ font-size: 17px; }}
.st-key-flock_panel [data-testid="stTextInputRootElement"],
.st-key-flock_panel [data-testid="stNumberInputContainer"],
.st-key-flock_panel [data-testid="stDateInputField"],
.st-key-flock_panel [data-testid="stFileUploaderDropzone"] {{ min-height: 50px; border: 0;
  border-radius: 14px; background: {p.TOUCH}; }}
.st-key-flock_panel [data-testid="stTextInputRootElement"] input,
.st-key-flock_panel [data-testid="stNumberInputContainer"] input,
.st-key-flock_panel [data-testid="stDateInputField"] [role="group"] {{ font-size: 17px; }}
.st-key-flock_panel [data-testid="stFormSubmitButton"] button {{ min-height: 54px;
  border-radius: 16px; }}
.st-key-flock_panel [data-testid="stFormSubmitButton"] button p {{ font-size: 18px;
  font-weight: 700; }}
[data-testid="stDownloadButton"] button p {{ font-size: 17px; font-weight: 600; }}
[data-testid="stDownloadButton"] button:hover {{ background: {p.HAIRLINE}; }}
.fs-weeks {{ width: 100%; margin: 0; border-collapse: collapse; table-layout: fixed;
  color: {p.INK}; }}
.fs-weeks th, .fs-weeks td {{ border: 0; padding: 14px 0 14px 8px; text-align: right;
  font-size: 17px; line-height: 1.2; font-weight: 500; vertical-align: middle; }}
.fs-weeks tbody tr {{ border-top: 1px solid {p.HAIRLINE}; }}
.fs-weeks thead th {{ padding-top: 8px; padding-bottom: 8px; font-size: 14px;
  color: {p.MUTED}; }}
.fs-weeks tr > :first-child {{ width: 15%; padding-left: 0; text-align: left; }}
.fs-weeks tbody th {{ font-weight: 700; }}
.fs-weeks td.gap {{ font-size: 14px; color: {p.MUTED}; }}
.st-key-source, .st-key-source [data-testid="stRadio"] {{ width: 100%; }}
.st-key-source [data-testid="stRadioGroup"] {{ display: grid; grid-auto-flow: column;
  grid-auto-columns: 1fr; gap: 0; width: 100%; box-sizing: border-box; padding: 4px;
  border-radius: 16px; background: {p.TOUCH}; }}
.st-key-source [data-testid="stRadioOption"] {{ display: flex; width: 100%; min-height: 44px;
  margin: 0;
  padding: 0; justify-content: center; align-items: center; border-radius: 12px;
  cursor: pointer; }}
.st-key-source [data-testid="stRadioOption"] > div > div:first-child {{ display: none; }}
.st-key-source [data-testid="stRadioOption"] p {{ font-size: clamp(14px, 4vw, 16px);
  white-space: nowrap; }}
.st-key-source [data-testid="stRadioOption"][data-selected] {{ background: #FFFFFF;
  box-shadow: 0 1px 4px rgba(20,36,28,.16); }}
.st-key-source [data-testid="stRadioOption"][data-selected] p {{ font-weight: 700; }}
.st-key-source [data-testid="stRadioOption"]:has(input:focus-visible) {{
  outline: 3px solid {p.GOOD}; }}
</style>
"""


def apply() -> None:
    st.html(_CSS)


def hide_choices() -> None:
    """Inside pages keep the choices (Streamlit needs them drawn) but do not show them."""
    st.html("<style>.st-key-flock_panel, .st-key-expert_panel { display: none; }</style>")
