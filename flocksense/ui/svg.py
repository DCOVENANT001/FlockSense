"""Small, static SVG charts in the app's own style.

Plain SVG instead of an interactive chart library: it looks the same on every
phone, sits inside a tappable card without stealing taps, and is easy to test
(the output is just a string). Pure functions: analysis in, markup out.
Streamlit's ``st.html`` strips inline ``<svg>``, so the views wrap these with
``html.image`` (an ``<img>`` with a data URI).
"""

from __future__ import annotations

import math

import numpy as np

from flocksense.alerts import AlertType
from flocksense.analysis import FlockAnalysis
from flocksense.ui import palette
from flocksense.ui.words import sale_week

# Plot area, drawn at about phone size so the labels stay readable.
_W, _H = 360, 220
_LEFT, _RIGHT, _TOP, _BOTTOM = 40, 348, 26, 190
_FONT = 'font-family="Segoe UI, Roboto, -apple-system, sans-serif"'
SVG_NS = "http://www.w3.org/2000/svg"


def _path(xs, ys) -> str:
    return " ".join(
        f"{'M' if i == 0 else 'L'}{x:.1f},{y:.1f}"
        for i, (x, y) in enumerate(zip(xs, ys, strict=True))
    )


def weight_chart(analysis: FlockAnalysis) -> str:
    """Weigh-ins, where they are heading (with the likely range) and normal for the breed."""
    flock, standard, prediction = analysis.flock, analysis.standard, analysis.prediction
    metrics = analysis.metrics
    today = int(metrics["age_days"].iloc[-1])
    x_max = max(flock.target_sale_age_days, today)

    weighed = metrics[metrics["avg_weight_kg"].notna()]
    forecast = None if prediction is None else prediction.forecast
    cutoff = analysis.summary["week"] if prediction is None else prediction.cutoff_week
    std_ages = np.arange(0, min(x_max, standard.max_age) + 1)
    std_weights = standard.weight_at(std_ages)
    peaks = [float(std_weights.max()), *weighed["avg_weight_kg"]]
    if prediction is not None:
        peaks.append(prediction.hi_kg)
    y_max = max(1, math.ceil(max(peaks) + 0.2))

    def x(age):
        return _LEFT + np.asarray(age, dtype=float) * (_RIGHT - _LEFT) / x_max

    def y(kg):
        return _BOTTOM - np.asarray(kg, dtype=float) * (_BOTTOM - _TOP) / y_max

    parts = [f'<svg xmlns="{SVG_NS}" viewBox="0 0 {_W} {_H}">']
    grid = "".join(f"M{_LEFT} {y(k):.1f}H{_RIGHT}" for k in range(y_max + 1))
    parts.append(f'<path d="{grid}" stroke="{palette.HAIRLINE}" stroke-width="1"/>')
    labels = [
        f'<text x="{_LEFT - 10}" y="{y(k) + 5:.1f}" text-anchor="end">{k if k else 0}'
        f"{' kg' if k else ''}</text>"
        for k in range(y_max + 1)
    ]
    ticks = {0: "Day 0", x_max: f"Day {x_max}"}
    if 6 <= today <= x_max - 6:
        ticks[today] = "Today"
    anchor = {0: "start", x_max: "end"}  # keep the end labels inside the picture
    labels += [
        f'<text x="{x(age):.1f}" y="{_H - 8}" '
        f'text-anchor="{anchor.get(age, "middle")}">{text}</text>'
        for age, text in ticks.items()
    ]
    parts.append(f'<g fill="{palette.MUTED}" font-size="12" {_FONT}>{"".join(labels)}</g>')

    parts.append(
        f'<path d="{_path(x(std_ages), y(std_weights))}" fill="none" stroke="{palette.GUIDE}" '
        'stroke-width="2" stroke-dasharray="4 4"/>'
    )
    if forecast is not None and len(forecast) > 1:
        band_x = np.concatenate([x(forecast["age_days"]), x(forecast["age_days"])[::-1]])
        band_y = np.concatenate([y(forecast["hi_kg"]), y(forecast["lo_kg"])[::-1]])
        parts.append(
            f'<path d="{_path(band_x, band_y)} Z" fill="{palette.FORECAST}" fill-opacity="0.16"/>'
        )
        parts.append(
            f'<path d="{_path(x(forecast["age_days"]), y(forecast["weight_kg"]))}" fill="none" '
            f'stroke="{palette.FORECAST}" stroke-width="3" stroke-linecap="round"/>'
        )

    used = weighed[weighed["week"] <= cutoff]
    later = weighed[weighed["week"] > cutoff]
    if len(used) > 1:
        parts.append(
            f'<path d="{_path(x(used["age_days"]), y(used["avg_weight_kg"]))}" fill="none" '
            f'stroke="{palette.GOOD}" stroke-width="2.5" stroke-linejoin="round"/>'
        )
    dots = [
        f'<circle cx="{x(r.age_days):.1f}" cy="{y(r.avg_weight_kg):.1f}" r="5"/>'
        for r in used.itertuples()
    ]
    parts.append(f'<g fill="{palette.GOOD}" stroke="#FFFFFF" stroke-width="2">{"".join(dots)}</g>')
    hollow = [
        f'<circle cx="{x(r.age_days):.1f}" cy="{y(r.avg_weight_kg):.1f}" r="5"/>'
        for r in later.itertuples()
    ]
    if hollow:
        parts.append(
            f'<g fill="#FFFFFF" stroke="{palette.GOOD}" stroke-width="2">{"".join(hollow)}</g>'
        )

    if prediction is None:
        return "".join([*parts, "</svg>"])
    end_x, end_y = x(prediction.target_age_days), y(prediction.point_kg)
    parts.append(
        f'<circle cx="{end_x:.1f}" cy="{end_y:.1f}" r="7" fill="{palette.FORECAST}" '
        'stroke="#FFFFFF" stroke-width="2.5"/>'
        f'<text x="{end_x - 8:.1f}" y="{end_y - 13:.1f}" text-anchor="end" font-size="17" '
        f'font-weight="600" fill="{palette.INK}" {_FONT}>{prediction.point_kg:.2f} kg</text>'
    )
    parts.append("</svg>")
    return "".join(parts)


def deaths_chart(analysis: FlockAnalysis) -> str:
    """Birds that died each week.

    Weeks that raised a warning are orange. Future weeks are dashed and empty;
    a past week with no record is dashed with a "?", never drawn as zero.
    """
    metrics = analysis.metrics
    flagged = {a.week for a in analysis.alerts if a.type is AlertType.MORTALITY_SPIKE}
    recorded = metrics[metrics["deaths"].notna()]
    deaths = dict(zip(recorded["week"].astype(int), recorded["deaths"].astype(int), strict=True))
    unknown = analysis.weeks_without_deaths
    n_weeks = max(sale_week(analysis), int(metrics["week"].max()))
    step, bar, base, top = 45, 30, 110, 25
    width = 30 + step * n_weeks
    tallest = max([1, *deaths.values()])

    bars, numbers, names = [], [], []
    for week in range(1, n_weeks + 1):
        left = 22 + step * (week - 1)
        centre = left + bar / 2
        names.append(f'<text x="{centre}" y="128">Wk {week}</text>')
        if week not in deaths:
            bars.append(
                f'<rect x="{left}" y="{base - 14}" width="{bar}" height="14" rx="6" fill="none" '
                f'stroke="{palette.GUIDE}" stroke-dasharray="3 3"/>'
            )
            if week in unknown:
                numbers.append(f'<text x="{centre}" y="{base - 21}">?</text>')
            continue
        height = max(deaths[week] / tallest * (base - top), 2)
        colour = palette.FORECAST if week in flagged else palette.BAR
        bars.append(
            f'<rect x="{left}" y="{base - height:.1f}" width="{bar}" height="{height:.1f}" '
            f'rx="6" fill="{colour}"/>'
        )
        numbers.append(f'<text x="{centre}" y="{base - height - 7:.1f}">{deaths[week]}</text>')

    return (
        f'<svg xmlns="{SVG_NS}" viewBox="0 0 {width} 140">'
        f'<path d="M14 {base}H{width - 10}" stroke="{palette.HAIRLINE}"/>'
        f"{''.join(bars)}"
        f'<g font-size="11" text-anchor="middle" {_FONT}>'
        f'<g fill="{palette.INK}" font-weight="600">{"".join(numbers)}</g>'
        f'<g fill="{palette.MUTED}">{"".join(names)}</g></g></svg>'
    )
