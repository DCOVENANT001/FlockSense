"""Write the SYNTHETIC demo dataset to ``data/synthetic/``.

Usage:
    python scripts/generate_synthetic.py
"""

from __future__ import annotations

from flocksense.config import get_settings
from flocksense.dataset import dataset_from_frames
from flocksense.paths import repo_path
from flocksense.standards import load_standards
from flocksense.synthetic import SYNTHETIC_FILE_PREFIX, generate_synthetic


def main() -> None:
    settings = get_settings()
    flocks, weekly = generate_synthetic(
        settings.synthetic, load_standards(), settings.defaults.target_sale_age_days
    )
    dataset_from_frames(flocks.astype(str), weekly)  # fail loudly if the generator breaks the contract

    folder = repo_path(settings.paths.synthetic_dir)
    folder.mkdir(parents=True, exist_ok=True)
    flocks.to_csv(folder / f"{SYNTHETIC_FILE_PREFIX}flocks.csv", index=False)
    weekly.to_csv(folder / f"{SYNTHETIC_FILE_PREFIX}weekly_records.csv", index=False)
    print(f"wrote {len(flocks)} SYNTHETIC flocks ({len(weekly)} weekly rows) to {folder}")


if __name__ == "__main__":
    main()
