"""Copy the agreed farm numbers from ``data/real/`` to ``data/public/``.

Only flocks listed under ``privacy.public_flocks`` in ``config.yaml`` are copied,
and never their notes. Run it after adding a new week, look at the result, then commit.

Usage:
    python scripts/publish_farm.py
"""

from __future__ import annotations

import pandas as pd

from flocksense.config import get_settings
from flocksense.dataset import load_dataset_dir
from flocksense.paths import repo_path
from flocksense.publish import public_tables


def main() -> None:
    settings = get_settings()
    private, public = repo_path(settings.paths.real_dir), repo_path(settings.paths.public_dir)
    load_dataset_dir(private)  # refuse to publish records that do not validate
    raw = [
        pd.read_csv(private / name, dtype=str, keep_default_na=False)
        for name in ("flocks.csv", "weekly_records.csv")
    ]
    flocks, weekly = public_tables(*raw, settings.privacy.public_flocks)
    public.mkdir(parents=True, exist_ok=True)
    flocks.to_csv(public / "flocks.csv", index=False, lineterminator="\n")
    weekly.to_csv(public / "weekly_records.csv", index=False, lineterminator="\n")
    load_dataset_dir(public)
    print(f"published {len(flocks)} flock(s), {len(weekly)} week(s) to {settings.paths.public_dir}")


if __name__ == "__main__":
    main()
