"""Write PLACEHOLDER breed-standard CSVs so the pipeline can run end to end.

THESE ARE NOT OFFICIAL NUMBERS. They come from a generic Gompertz curve with
round, made-up parameters, and both breeds get the *same* curve, so that nobody
mistakes them for real Ross 308 or Cobb 500 values. Every row's ``source``
starts with "PLACEHOLDER", which the loader detects and the app displays.

Replace each file with the official performance objectives transcribed from
the breeder's document (keeping the same columns) and cite it in ``source``.

Usage:
    python scripts/make_placeholder_standards.py
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from flocksense.config import get_settings
from flocksense.growth import gompertz
from flocksense.paths import repo_path

# Generic placeholder curve. Round numbers chosen only so that the synthetic demo
# has a plausible S-shaped curve; they are not taken from any breed document.
PLACEHOLDER_A_KG = 6.5
PLACEHOLDER_HATCH_KG = 0.04
PLACEHOLDER_K_PER_DAY = 0.04
# Placeholder feed: cumulative feed per bird = weight gained × a ratio that rises
# linearly with age (feed efficiency worsens as birds grow).
PLACEHOLDER_FEED_RATIO_AT_0 = 1.1
PLACEHOLDER_FEED_RATIO_SLOPE = 0.012

AGES_DAYS = np.arange(0, 57, 7)  # 0, 7, ..., 56
BREEDS = {
    "ross_308": "Aviagen Ross 308 Broiler Performance Objectives",
    "cobb_500": "Cobb-Vantress Cobb 500 Broiler Performance & Nutrition Supplement",
}


def placeholder_table(official_document: str) -> pd.DataFrame:
    """Build one placeholder table whose ``source`` names the document to replace it with."""
    b = np.log(PLACEHOLDER_A_KG / PLACEHOLDER_HATCH_KG)
    weight = gompertz(AGES_DAYS, PLACEHOLDER_A_KG, b, PLACEHOLDER_K_PER_DAY)
    feed_ratio = PLACEHOLDER_FEED_RATIO_AT_0 + PLACEHOLDER_FEED_RATIO_SLOPE * AGES_DAYS
    cum_feed = (weight - weight[0]) * feed_ratio
    return pd.DataFrame(
        {
            "age_days": AGES_DAYS,
            "body_weight_kg": weight.round(4),
            "cum_feed_kg_per_bird": cum_feed.round(4),
            "source": f"PLACEHOLDER - not official values; replace with {official_document}",
            "source_year": "",
        }
    )


def main() -> None:
    folder = repo_path(get_settings().paths.breed_standards_dir)
    folder.mkdir(parents=True, exist_ok=True)
    for breed, document in BREEDS.items():
        path = folder / f"{breed}.csv"
        placeholder_table(document).to_csv(path, index=False)
        print(f"wrote {path.relative_to(repo_path('.'))} (PLACEHOLDER)")


if __name__ == "__main__":
    main()
