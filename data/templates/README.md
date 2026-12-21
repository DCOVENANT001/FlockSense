# Data templates

Blank templates for the two files FlockSense reads. Fill in one row per flock
and one row per flock per week. The app's upload page links to these files.

## `flocks_template.csv`: one row per flock

| Column | Type | Rules | Meaning |
|---|---|---|---|
| `flock_id` | text | unique | Your name for the batch, e.g. `F2025_03` |
| `farm_code` | text | anonymised | A code, not the farm's name, e.g. `FARM_A` |
| `breed` | text | `ross_308`, `cobb_500` or `unknown` | Strain of the chicks |
| `start_date` | date | `YYYY-MM-DD` | Day the chicks were placed |
| `chicks_placed` | whole number | > 0 | Number of day-old chicks placed |
| `target_sale_age_days` | whole number | optional, default 42 | Planned age at sale |
| `is_synthetic` | true/false | | `false` for real records |

## `weekly_records_template.csv`: one row per flock per week

| Column | Type | Rules | Meaning |
|---|---|---|---|
| `flock_id` | text | must match `flocks` | Which flock |
| `week` | whole number | 1, 2, 3 ... with no gaps | Week of age (week 1 = days 1 to 7) |
| `avg_weight_kg` | number | optional, > 0 | Average weight of a sample of birds, in **kilograms** |
| `feed_kg` | number | ≥ 0 | Feed used **that week** by the whole flock, in kg |
| `deaths` | whole number | ≥ 0 | Birds that died **that week** |
| `notes` | text | optional | Anything unusual (heat, vaccination, outbreak) |

Leave `avg_weight_kg` blank if you did not weigh that week. Do **not** skip a
week's row: feed and deaths are needed for every week.
