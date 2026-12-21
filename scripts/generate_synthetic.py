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
    # Fail loudly if the generator ever breaks the data contract.
    dataset_from_frames(flocks.astype(str), weekly)

    folder = repo_path(settings.paths.synthetic_dir)
    folder.mkdir(parents=True, exist_ok=True)
    for name, frame in (("flocks", flocks), ("weekly_records", weekly)):
        frame.to_csv(
            folder / f"{SYNTHETIC_FILE_PREFIX}{name}.csv", index=False, lineterminator="\n"
        )
    print(f"wrote {len(flocks)} SYNTHETIC flocks ({len(weekly)} weekly rows) to {folder}")


if __name__ == "__main__":
    main()
