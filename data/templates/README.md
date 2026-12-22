# Data templates

Blank templates for the two files FlockSense reads. Fill in one row per flock
and one row per flock per week. The app's upload page links to these files.

## `flocks_template.csv`: one row per flock

| Column | Type | Rules | Meaning |
|---|---|---|---|
| `flock_id` | text | unique | Your name for the batch, e.g. `F2025_03` |
| `farm_code` | text | | A short code for the farm, e.g. `FARM_A` |
| `breed` | text | `ross_308`, `cobb_500`, `unknown` or blank | Strain of the chicks (blank = unknown) |
| `start_date` | date | `YYYY-MM-DD` | Day the chicks were placed |
| `chicks_placed` | whole number | > 0 | Number of day-old chicks placed |
| `target_sale_age_days` | whole number | optional, default 42 | Planned age at sale |
| `is_synthetic` | true/false | | `false` for real records |
| `farm_name`, `location` | text | optional | Shown on the dashboard. Only with the farmer's agreement |
| `start_date_confirmed` | true/false | optional, default true | `false` if the farmer is not sure of the date |
| `data_notes` | text | needed if the date is not confirmed | Doubts about the records, in plain words |

## `weekly_records_template.csv`: one row per flock per week

| Column | Type | Rules | Meaning |
|---|---|---|---|
| `flock_id` | text | must match `flocks` | Which flock |
| `week` | whole number | 1, 2, 3 ... with no gaps | Week of age (week 1 = days 1 to 7) |
| `avg_weight_kg` | number | optional, > 0 | Average weight of a sample of birds, in **kilograms** |
| `min_weight_kg`, `max_weight_kg` | number | optional | Lightest and heaviest bird weighed, in kg |
| `cum_feed_bags` | number | optional, never goes down | Bags eaten **in total since day 0**. Use this *or* `feed_kg`, not both |
| `feed_kg` | number | optional, ≥ 0 | Feed used **that week** by the whole flock, in kg |
| `deaths` | whole number | optional, ≥ 0 | Birds that died **that week** |
| `notes` | text | optional | Anything unusual (heat, vaccination, outbreak) |

**Blank means "not recorded"; type `0` only when it really was zero.** Do not skip
a week's row, even if most of it is blank.

To add a week, add one line at the end of the file, for example (made-up numbers):

```
F2025_03,4,1.20,0.90,1.50,2,11,,
```
