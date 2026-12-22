"""One-page flock report as CSV and PDF.

The PDF uses fpdf2's built-in Helvetica, which covers Latin-1 only, so text is
passed through ``_latin1`` to replace characters it cannot draw.
"""

from __future__ import annotations

import io

import pandas as pd
from fpdf import FPDF

from flocksense.analysis import FlockAnalysis
from flocksense.predict import METHOD_LABELS
from flocksense.ui.words import assumptions

_REPORT_COLUMNS = {
    "week": "Week",
    "birds_alive": "Alive",
    "deaths": "Deaths",
    "cum_mortality_pct": "Cum. mort. %",
    "avg_weight_kg": "Weight kg",
    "pct_of_standard": "% of std",
    "cum_feed_per_bird_kg": "Feed/bird kg",
    "fcr": "FCR",
    "epef": "EPEF",
}


def _latin1(text: str) -> str:
    replacements = {
        "“": '"',
        "”": '"',
        "≥": ">=",
        "≤": "<=",
        "–": "-",
        "—": "-",
        "×": "x",
        "’": "'",
        "→": "->",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text.encode("latin-1", "replace").decode("latin-1")


def headline(analysis: FlockAnalysis) -> dict[str, str]:
    """The headline numbers as display strings (shared by the app and the reports)."""
    s, flock = analysis.summary, analysis.flock
    farm = ", ".join(x for x in (flock.farm_name, flock.location) if x)
    known = " (known deaths only)" if analysis.weeks_without_deaths else ""
    return {
        "Data": "SYNTHETIC (demo, not a real farm)"
        if analysis.flock.is_synthetic
        else f"Real farm data{': ' + farm if farm else ''}",
        "Flock": analysis.flock.flock_id,
        "Farm": analysis.flock.farm_code,
        "Breed": analysis.flock.breed.value,
        "Chicks placed": f"{analysis.flock.chicks_placed:,}",
        "Records up to": f"week {s['week']}",
        "Birds alive": f"{s['birds_alive']:,}{known}",
        "Mortality": f"{s['cum_mortality_pct']:.1f}%{known}",
        "FCR": "not enough records"
        if s["fcr"] is None
        else f"{s['fcr']:.2f} (week {s['fcr_week']})",
        **_estimate_lines(analysis),
        **_forecast_lines(analysis),
        "Breed standard": analysis.standard.source
        + ("" if analysis.breed_confirmed else " (reference only, breed not confirmed)"),
        **({"Assumptions": " ".join(notes)} if (notes := assumptions(analysis)) else {}),
        **({"Notes on records": flock.data_notes} if flock.data_notes else {}),
    }


def _estimate_lines(analysis: FlockAnalysis) -> dict[str, str]:
    lines = {}
    if e := analysis.feed_estimate:
        reference = "" if e.reference_fcr is None else f"; reference {e.reference_fcr:.2f}"
        lines["FCR (estimate)"] = (
            f"{e.fcr:.2f} to day {e.age_days}, from {e.bags:g} bags of an assumed {e.bag_kg:g} kg"
            f"{reference}"
        )
    if analysis.weight_spreads:
        w = analysis.weight_spreads[-1]
        lines["Weight spread"] = (
            f"week {w.week}: highest minus lowest {w.spread_kg:.2f} kg, "
            f"{w.pct_of_avg:.0f}% of average (not a CV)"
        )
    return lines


def _forecast_lines(analysis: FlockAnalysis) -> dict[str, str]:
    p = analysis.prediction
    if p is None:
        return {
            "Predicted sale weight": f"Need more weeks of data. {analysis.no_forecast_reason or ''}"
        }
    kind = "rough range" if p.rough else "90% interval"
    return {
        "Predicted sale weight": (
            f"{p.point_kg:.2f} kg ({kind} {p.lo_kg:.2f} to {p.hi_kg:.2f}) "
            f"at {p.target_age_days} days, from records up to week {p.cutoff_week}"
        ),
        "Forecast method": METHOD_LABELS[p.method]
        + (f" (fallback: {p.fallback_reason})" if p.used_fallback else ""),
        "Forecast notes": " ".join(p.notes) or "-",
    }


def report_csv(analysis: FlockAnalysis) -> bytes:
    """Headline block, a blank line, then the weekly metrics table."""
    buffer = io.StringIO()
    pd.DataFrame(list(headline(analysis).items()), columns=["item", "value"]).to_csv(
        buffer, index=False, lineterminator="\n"
    )
    buffer.write("\n")
    analysis.metrics.to_csv(buffer, index=False, float_format="%.4f", lineterminator="\n")
    if analysis.alerts:
        buffer.write("\n")
        pd.DataFrame([a.as_dict() for a in analysis.alerts]).to_csv(
            buffer, index=False, lineterminator="\n"
        )
    return buffer.getvalue().encode("utf-8")


def _format_cell(column: str, value) -> str:
    if pd.isna(value):
        return "not recorded" if column in {"deaths", "avg_weight_kg"} else "-"
    if column in {"week", "birds_alive", "deaths"}:
        return f"{int(value):,}"
    if column in {"epef", "pct_of_standard", "cum_mortality_pct"}:
        return f"{value:.1f}" if column != "epef" else f"{value:.0f}"
    return f"{value:.2f}"


def report_pdf(analysis: FlockAnalysis) -> bytes:
    """A single A4 page: headline, alerts and the weekly table."""
    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(auto=True, margin=12)
    pdf.add_page()
    width = pdf.epw

    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(
        width,
        9,
        _latin1(f"FlockSense report: {analysis.flock.flock_id}"),
        new_x="LMARGIN",
        new_y="NEXT",
    )
    if analysis.flock.is_synthetic:
        pdf.set_text_color(180, 0, 0)
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(
            width,
            6,
            "SYNTHETIC DATA: demonstration only, not a real farm.",
            new_x="LMARGIN",
            new_y="NEXT",
        )
        pdf.set_text_color(0, 0, 0)
    if analysis.standard.is_placeholder:
        pdf.set_font("Helvetica", "I", 8)
        pdf.multi_cell(
            width,
            4,
            "Breed standard values are PLACEHOLDERS, not official figures.",
            new_x="LMARGIN",
            new_y="NEXT",
        )
    pdf.ln(2)

    pdf.set_font("Helvetica", "", 9)
    for key, value in headline(analysis).items():
        pdf.set_font("Helvetica", "B", 9)
        pdf.cell(42, 5, _latin1(key))
        pdf.set_font("Helvetica", "", 9)
        pdf.multi_cell(width - 42, 5, _latin1(value), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(width, 6, "Alerts", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    if not analysis.alerts:
        pdf.cell(width, 5, "No alerts.", new_x="LMARGIN", new_y="NEXT")
    for alert in analysis.alerts:
        pdf.multi_cell(
            width,
            4.5,
            _latin1(f"[{alert.severity.value.upper()}] {alert.message}"),
            new_x="LMARGIN",
            new_y="NEXT",
        )
    pdf.ln(2)

    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(width, 6, "Weekly records and metrics", new_x="LMARGIN", new_y="NEXT")
    col_width = width / len(_REPORT_COLUMNS)
    pdf.set_font("Helvetica", "B", 8)
    for label in _REPORT_COLUMNS.values():
        pdf.cell(col_width, 5, label, border=1, align="C")
    pdf.ln()
    pdf.set_font("Helvetica", "", 8)
    for _, row in analysis.metrics.iterrows():
        for column in _REPORT_COLUMNS:
            pdf.cell(col_width, 5, _format_cell(column, row[column]), border=1, align="R")
        pdf.ln()

    pdf.ln(2)
    pdf.set_font("Helvetica", "I", 7)
    pdf.multi_cell(
        width,
        3.5,
        "FCR excludes the weight of birds that died (not recorded), so it is slightly higher "
        "than a mortality-corrected FCR. Generated by FlockSense.",
        new_x="LMARGIN",
        new_y="NEXT",
    )
    return bytes(pdf.output())
