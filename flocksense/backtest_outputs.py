"""Turn a ``BacktestResult`` into the tables and figures shown in the README.

Kept apart from ``validate.py`` so the backtest logic has no plotting or file
I/O in it. Figures use matplotlib (static PNGs suit a README); the app uses Plotly.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # no display needed (CI, servers)
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from flocksense.predict import METHOD_LABELS, Method  # noqa: E402
from flocksense.validate import BacktestResult  # noqa: E402

_COLOURS = {Method.CURVE_SCALING.value: "#4C72B0", Method.GOMPERTZ.value: "#DD8452"}


def summary_to_markdown(summary: pd.DataFrame) -> str:
    """Render the summary table as GitHub-flavoured Markdown."""
    if summary.empty:
        return "_No completed flocks to evaluate._\n"
    header = (
        "| Data | Method | Cutoff week | Flocks | MAE (kg) | MAPE (%) | "
        "90% interval coverage (%) | Fallbacks |"
    )
    lines = [header, "|---|---|---:|---:|---:|---:|---:|---:|"]
    for row in summary.itertuples(index=False):
        label = METHOD_LABELS[Method(row.method)]
        lines.append(
            f"| {row.data_source} | {label} | {row.cutoff_week} | {row.n_flocks} | "
            f"{row.mae_kg:.3f} | {row.mape_pct:.1f} | {row.coverage_90_pct:.0f} | "
            f"{int(row.n_fallbacks)} |"
        )
    return "\n".join(lines) + "\n"


def _metric_by_cutoff(summary: pd.DataFrame, column: str, ylabel: str, title: str, path: Path):
    fig, axes = plt.subplots(
        1, summary["data_source"].nunique(), figsize=(6.5, 4), squeeze=False, sharey=True
    )
    for ax, (source, part) in zip(axes[0], summary.groupby("data_source"), strict=True):
        for method, rows in part.groupby("method"):
            ax.plot(
                rows["cutoff_week"],
                rows[column],
                marker="o",
                color=_COLOURS.get(method),
                label=METHOD_LABELS[Method(method)],
            )
        n = int(part["n_flocks"].max())
        ax.set(title=f"{source} data (n = {n} flocks)", xlabel="Records up to week")
        ax.set_xticks(sorted(part["cutoff_week"].unique()))
        ax.grid(alpha=0.3)
    axes[0][0].set_ylabel(ylabel)
    if column == "coverage_90_pct":
        for ax in axes[0]:
            ax.axhline(90, color="grey", linestyle="--", linewidth=1, label="Target 90%")
            ax.set_ylim(0, 105)
    axes[0][-1].legend(fontsize=8)
    fig.suptitle(title)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def _predicted_vs_actual(predictions: pd.DataFrame, cutoff: int, path: Path) -> None:
    rows = predictions[predictions["cutoff_week"] == cutoff]
    fig, ax = plt.subplots(figsize=(5, 5))
    for method, part in rows.groupby("method"):
        ax.errorbar(
            part["actual_kg"],
            part["predicted_kg"],
            yerr=[part["predicted_kg"] - part["lo_kg"], part["hi_kg"] - part["predicted_kg"]],
            fmt="o",
            alpha=0.6,
            markersize=4,
            capsize=2,
            color=_COLOURS.get(method),
            label=METHOD_LABELS[Method(method)],
        )
    low = min(rows["actual_kg"].min(), rows["predicted_kg"].min()) * 0.95
    high = max(rows["actual_kg"].max(), rows["predicted_kg"].max()) * 1.05
    ax.plot([low, high], [low, high], color="grey", linestyle="--", linewidth=1, label="Perfect")
    ax.set(
        xlim=(low, high),
        ylim=(low, high),
        xlabel="Actual weight at sale age (kg)",
        ylabel="Predicted weight (kg)",
        title=f"Forecast from records up to week {cutoff}",
    )
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def save_backtest_outputs(result: BacktestResult, folder: str | Path) -> list[Path]:
    """Write tables (CSV, Markdown) and figures (PNG) to ``folder``; return the paths."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    written = []

    for name, frame in (("predictions", result.predictions), ("summary", result.summary)):
        path = folder / f"backtest_{name}.csv"
        frame.to_csv(path, index=False, float_format="%.4f", lineterminator="\n")
        written.append(path)

    markdown = folder / "backtest_summary.md"
    markdown.write_text(summary_to_markdown(result.summary), encoding="utf-8")
    written.append(markdown)

    if result.summary.empty:
        return written
    for column, ylabel, title, name in (
        ("mape_pct", "MAPE (%)", "Forecast error by how early the forecast is made", "mape"),
        (
            "coverage_90_pct",
            "Coverage (%)",
            "How often the 90% interval contains the truth",
            "coverage",
        ),
    ):
        path = folder / f"backtest_{name}_by_cutoff.png"
        _metric_by_cutoff(result.summary, column, ylabel, title, path)
        written.append(path)
    for cutoff in sorted(result.predictions["cutoff_week"].unique()):
        path = folder / f"backtest_pred_vs_actual_week{cutoff}.png"
        _predicted_vs_actual(result.predictions, int(cutoff), path)
        written.append(path)
    return written
