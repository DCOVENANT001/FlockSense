# Real farm data (not committed)

Everything in this folder except this README and `.gitkeep` is ignored by git
(see `.gitignore`). Real records stay on the researcher's machine.

Files (columns are explained in `data/templates/README.md`):

- `flocks.csv`: one row per flock
- `weekly_records.csv`: one row per flock per week

**When a farmer sends a new week,** add one line at the end of `weekly_records.csv`.
Leave blank whatever they did not record. The app picks it up on refresh.

To update the online app too, run `python scripts/publish_farm.py`, check
`data/public/`, then commit and push.

Rules:

1. The farmer has agreed to the records being used for this research.
2. A farm's name or location goes in only if the farmer agreed to it being shown;
   otherwise use a code (e.g. `FARM_A`). Never phone numbers or personal details.
3. `is_synthetic` is `false`.
4. Doubts about the records go in `data_notes`. Never fill a gap with a guess.
