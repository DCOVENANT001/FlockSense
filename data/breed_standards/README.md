# Breed standards

One CSV per breed: `ross_308.csv`, `cobb_500.csv`.

| Column | Unit | Meaning |
|---|---|---|
| `age_days` | days | Bird age (0 = day of placement) |
| `body_weight_kg` | kg | Expected average live weight (as-hatched or mixed-sex, as published) |
| `cum_feed_kg_per_bird` | kg/bird | Expected cumulative feed eaten per bird |
| `source` | text | Full citation of the document the row was transcribed from |
| `source_year` | year | Publication year of that document |

## Sources

| File | Document | Table |
|---|---|---|
| `ross_308.csv` | Aviagen, [Ross 308/308 FF Broiler: Performance Objectives 2022](https://aa-na.aviagen.com/assets/Tech_Center/Ross_Broiler/RossxRoss308-BroilerPerformanceObjectives2022-EN.pdf) | As-Hatched Performance, metric, p. 3 |
| `cobb_500.csv` | Cobb-Vantress, [Cobb500 Broiler Performance & Nutrition Supplement (2022)](https://www.cobbgenetics.com/assets/Cobb-Files/2022-Cobb500-Broiler-Performance-Nutrition-Supplement.pdf) | Metric, As Hatched, p. 2 |

Weekly rows (day 0 to 56), grams converted to kilograms. Read on 2026-12-22 and
checked by eye against the page, because automatic extraction shifted some feed
values by a few rows. Day-0 feed is entered as 0; the tables leave it blank.

These are **targets** under good management, not averages. Aviagen says average
performance may be lower.

## Updating them

Transcribe the new table, fill `source` and `source_year`, run
`pytest tests/test_standards.py`, then rebuild in the order given in
`scripts/README.md`.
