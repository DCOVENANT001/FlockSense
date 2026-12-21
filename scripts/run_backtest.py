"""Run the leave-future-out backtest and save tables and figures.

Synthetic and real flocks are evaluated separately and labelled as such.
Real flocks are read from ``data/real/`` only if those files exist locally.

Usage:
    python scripts/run_backtest.py
"""

from __future__ import annotations

import pandas as pd

from flocksense.backtest_outputs import save_backtest_outputs, summary_to_markdown
from flocksense.config import get_settings
from flocksense.dataset import Dataset, load_dataset_dir
from flocksense.paths import repo_path
from flocksense.synthetic import SYNTHETIC_FILE_PREFIX
from flocksense.validate import run_backtest


def load_all() -> Dataset:
    """Synthetic data, plus real data from ``data/real/`` when present."""
    paths = get_settings().paths
    parts = [load_dataset_dir(repo_path(paths.synthetic_dir), prefix=SYNTHETIC_FILE_PREFIX)]
    real_dir = repo_path(paths.real_dir)
    if (real_dir / "flocks.csv").exists():
        parts.append(load_dataset_dir(real_dir))
        print(f"including real flocks from {real_dir}")
    else:
        print("no real data found in data/real/; evaluating synthetic flocks only")
    return Dataset(
        flocks=pd.concat([p.flocks for p in parts], ignore_index=True),
        weekly=pd.concat([p.weekly for p in parts], ignore_index=True),
    )


def main() -> None:
    settings = get_settings()
    result = run_backtest(load_all(), settings)
    for flock_id, reason in result.skipped.items():
        print(f"skipped {flock_id}: {reason}")

    written = save_backtest_outputs(result, repo_path(settings.paths.figures_dir))
    if result.calibration is not None:
        result.calibration.save(repo_path(settings.paths.calibration_file))
        written.append(repo_path(settings.paths.calibration_file))

    print()
    print(summary_to_markdown(result.summary))
    for path in written:
        print(f"wrote {path.relative_to(repo_path('.'))}")


if __name__ == "__main__":
    main()
