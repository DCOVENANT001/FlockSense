"""Pieces shared by every screen: report downloads and the honesty notes at the bottom."""

from __future__ import annotations

import streamlit as st

from flocksense.analysis import FlockAnalysis
from flocksense.report import report_csv, report_pdf


def downloads(a: FlockAnalysis) -> None:
    stem = f"flocksense_{a.flock.flock_id}" + ("_SYNTHETIC" if a.flock.is_synthetic else "")
    col1, col2 = st.columns(2)
    col1.download_button(
        "Download report (PDF)", report_pdf(a), f"{stem}.pdf", "application/pdf", width="stretch"
    )
    col2.download_button(
        "Download numbers (CSV)", report_csv(a), f"{stem}.csv", "text/csv", width="stretch"
    )
    with st.expander("All the numbers, week by week"):
        st.dataframe(a.metrics.round(3), hide_index=True, width="stretch")


def footer(a: FlockAnalysis) -> None:
    notes = []
    if a.flock.is_synthetic:
        notes.append("This is synthetic practice data, made by a computer. It is not a real farm.")
    if a.standard.is_averaged:
        notes.append("The breed is not known, so “normal” is the average of the breeds we have.")
    if a.standard.is_placeholder:
        notes.append("“Normal” numbers are stand-ins until the official breed charts are added.")
    if notes:
        st.html(f'<p class="fs-foot">{" ".join(notes)}</p>')
