"""Plotly figures for the app. Pure functions: analysis in, figure out (no Streamlit)."""

from __future__ import annotations

import numpy as np
import plotly.graph_objects as go

from flocksense.alerts import AlertType
from flocksense.analysis import FlockAnalysis
from flocksense.predict import METHOD_LABELS

STANDARD_COLOUR = "#7F7F7F"
ACTUAL_COLOUR = "#1F77B4"
FORECAST_COLOUR = "#DD8452"
ALERT_COLOUR = "#D62728"

_LAYOUT = {
    "margin": {"l": 10, "r": 10, "t": 40, "b": 10},
    "legend": {"orientation": "h", "y": -0.25},
    "height": 380,
    "hovermode": "x unified",
}


def growth_chart(analysis: FlockAnalysis) -> go.Figure:
    """Actual weights vs the breed standard vs the forecast with its interval band."""
    flock, standard, prediction = analysis.flock, analysis.standard, analysis.prediction
    fig = go.Figure()

    end_age = min(max(flock.target_sale_age_days, flock.weekly["age_days"].max()), standard.max_age)
    ages = np.arange(0, end_age + 1)
    label = "Breed standard" + (" (PLACEHOLDER values)" if standard.is_placeholder else "")
    fig.add_trace(
        go.Scatter(
            x=ages,
            y=standard.weight_at(ages),
            name=label,
            mode="lines",
            line={"color": STANDARD_COLOUR, "dash": "dash"},
        )
    )

    forecast = prediction.forecast
    if forecast is not None and len(forecast) > 1:
        fig.add_trace(
            go.Scatter(
                x=np.concatenate([forecast["age_days"], forecast["age_days"][::-1]]),
                y=np.concatenate([forecast["hi_kg"], forecast["lo_kg"][::-1]]),
                fill="toself",
                fillcolor="rgba(221,132,82,0.2)",
                line={"width": 0},
                name="90% interval",
                hoverinfo="skip",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=forecast["age_days"],
                y=forecast["weight_kg"],
                mode="lines",
                name=f"Forecast ({METHOD_LABELS[prediction.method]})",
                line={"color": FORECAST_COLOUR},
            )
        )

    weighed = analysis.metrics[analysis.metrics["avg_weight_kg"].notna()]
    used = weighed["week"] <= prediction.cutoff_week
    fig.add_trace(
        go.Scatter(
            x=weighed.loc[used, "age_days"],
            y=weighed.loc[used, "avg_weight_kg"],
            mode="markers",
            name="Weighed (used by forecast)",
            marker={"color": ACTUAL_COLOUR, "size": 10},
        )
    )
    if (~used).any():
        fig.add_trace(
            go.Scatter(
                x=weighed.loc[~used, "age_days"],
                y=weighed.loc[~used, "avg_weight_kg"],
                mode="markers",
                name="Weighed (after cutoff)",
                marker={"color": ACTUAL_COLOUR, "size": 10, "symbol": "circle-open"},
            )
        )

    fig.add_trace(
        go.Scatter(
            x=[prediction.target_age_days],
            y=[prediction.point_kg],
            mode="markers",
            name="Predicted sale weight",
            marker={"color": FORECAST_COLOUR, "size": 12, "symbol": "diamond"},
            error_y={
                "type": "data",
                "symmetric": False,
                "array": [prediction.hi_kg - prediction.point_kg],
                "arrayminus": [prediction.point_kg - prediction.lo_kg],
            },
        )
    )
    fig.update_layout(
        title="Average live weight", xaxis_title="Age (days)", yaxis_title="Weight (kg)", **_LAYOUT
    )
    return fig


def mortality_chart(analysis: FlockAnalysis) -> go.Figure:
    """Weekly deaths, with weeks that raised a mortality alert in red."""
    metrics = analysis.metrics
    alert_weeks = {a.week for a in analysis.alerts if a.type is AlertType.MORTALITY_SPIKE}
    colours = [ALERT_COLOUR if w in alert_weeks else ACTUAL_COLOUR for w in metrics["week"]]
    fig = go.Figure(
        go.Bar(
            x=metrics["week"],
            y=metrics["deaths"],
            marker_color=colours,
            customdata=metrics["weekly_mortality_pct"],
            hovertemplate="Week %{x}: %{y} deaths (%{customdata:.2f}% of birds)<extra></extra>",
        )
    )
    fig.update_layout(
        title="Deaths per week (red = alert)",
        xaxis_title="Week",
        yaxis_title="Deaths",
        xaxis={"dtick": 1},
        **{**_LAYOUT, "height": 300},
    )
    return fig
