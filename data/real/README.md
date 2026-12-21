# Real farm data (not committed)

Everything in this folder except this README and `.gitkeep` is ignored by git
(see `.gitignore`). Real records stay on the researcher's machine.

Put files here as:

- `flocks.csv`
- `weekly_records.csv`

Rules before any real data is used:

1. The farmer has given consent for the records to be used for this research.
2. The farm is identified only by an anonymised code (e.g. `FARM_A`). No names,
   locations or phone numbers anywhere in the files.
3. `is_synthetic` is `false`.

The app and the backtest pick these files up automatically when they exist.
