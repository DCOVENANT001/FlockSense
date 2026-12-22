# FlockSense

**Turning the weekly records small broiler farmers already keep into performance
metrics, a breed-standard benchmark, a sale-weight forecast with an uncertainty
interval, and explainable early warnings.**

[![CI](https://github.com/DCOVENANT001/FlockSense/actions/workflows/ci.yml/badge.svg)](https://github.com/DCOVENANT001/FlockSense/actions/workflows/ci.yml)
**Live app:** [flocksense.streamlit.app](https://flocksense.streamlit.app) (it sleeps when nobody visits; one click wakes it)

> ⚠️ **Status (December 2026).** All results below come from **synthetic** flocks.
> They check that the pipeline works; they are not evidence about real farms. The first real flock is still growing (§7.2).

---

Thanks to GK's Farm for sharing their flock records.

## 1. Summary

Small broiler farmers record five things each week: chicks placed, bird age,
feed used, average weight (when they weigh) and deaths. FlockSense turns those
records into standard poultry-science metrics (livability, FCR, ADG, EPEF),
compares growth with the breed's published growth curve, forecasts live weight
at sale age with a 90% interval, and raises plain-English warnings. The design
favours methods a farmer and a reviewer can both follow over model complexity,
and every forecast method is judged by a leave-future-out backtest.

## 2. Problem and context

Many broiler flocks in Nigeria are raised on small farms of a few hundred to a
few thousand birds, where records are kept by hand and decisions about feed,
health and the sale date are made by experience.
_[Owner to add: cited figures on the share of Nigerian broiler production from
smallholders, and typical flock sizes. Source required.]_

Two decisions matter most and are made under uncertainty:

- **When and at what weight to sell.** The price a bird fetches depends on its
  size, so knowing early whether a flock will reach a target weight affects
  feed purchases, the sale date and negotiations with buyers.
  _[Owner to confirm: how buyers price birds on the farms studied, per bird by
  size grade or per kg.]_
- **When to act on a problem.** Rising mortality, slow growth or poor feed
  conversion usually show in the records weeks before they show in the
  final weight, but only if someone compares the numbers with a benchmark.

Commercial broiler-management software assumes automated weighing,
environmental sensors and large data volumes. FlockSense asks what can be done
with the records a smallholder already keeps.

## 3. Research question

> **Can simple weekly farm records predict broiler live weight at sale age
> accurately enough, and early enough, to support management decisions on
> small Nigerian farms?**

Operationally: using records up to week 2, 3 or 4 only, how large is the
error (MAE, MAPE) of the forecast weight at 42 days, and how often does the
90% interval contain the true weight?

## 4. Data

### 4.1 Inputs (data contract)

Farmers provide only chicks placed, age, feed used, average weight and deaths.

| File | Key columns |
|---|---|
| `flocks.csv` | `flock_id`, `farm_code`, `breed` (`ross_308`, `cobb_500`, `unknown` or blank), `start_date`, `chicks_placed`, `target_sale_age_days` (default 42), `is_synthetic`; optional `farm_name`, `location`, `start_date_confirmed`, `data_notes` |
| `weekly_records.csv` | `flock_id`, `week` (age = week × 7 days), `avg_weight_kg`, `min_weight_kg`, `max_weight_kg`, `deaths`, `feed_kg` (whole flock, that week) **or** `cum_feed_bags` (total since day 0), `notes` |
| `breed_standards/<breed>.csv` | `age_days`, `body_weight_kg`, `cum_feed_kg_per_bird`, `source`, `source_year` |

All uploads are validated with pydantic (`flocksense/schemas.py`). Every
problem is reported at once, in plain English, with the spreadsheet row number,
for example _"Row 4, column 'deaths' must be 0 or more (you entered '-2')."_
A blank cell means "not recorded" and is never read as zero; a missing **week**
is rejected.

### 4.2 Sources, consent and anonymisation

| Data | Status | Location |
|---|---|---|
| Synthetic flocks (40) | Generated, seeded, labelled `synthetic` everywhere | `data/synthetic/` (committed) |
| Breed standards | Official as-hatched targets: Aviagen *Ross 308/308 FF Broiler Performance Objectives* (2022) and Cobb-Vantress *Cobb500 Broiler Performance & Nutrition Supplement* (2022) | `data/breed_standards/` |
| Real flock | GK's Farm, Nigeria (one flock, still growing) | Raw records in `data/real/` (**gitignored**); agreed numbers in `data/public/` (committed) |

Raw records never enter git; CI fails if any file under `data/real/` other
than its README is tracked. With the farmer's agreement, `scripts/publish_farm.py`
copies the numbers the dashboard shows, and nothing else (no record-book notes), to
`data/public/`, which is what the online app reads. A farm is named only if it agreed to be; otherwise
it gets a code.

### 4.3 Gaps and missingness

- Farmers skip weighings. Weight-based metrics are computed only for weighed
  weeks; nothing is interpolated.
- **Deaths not recorded** stay missing. Birds alive is then "at most", from the
  known deaths, and any metric that would be biased (measured FCR, EPEF) is blank.
- **Feed counted in bags** is a running total and is never split into weeks. It
  gives an *estimated* cumulative FCR (`flocksense/estimates.py`):
  `bags × bag size ÷ (birds alive × average weight − chicks placed × chick weight)`.
  Bag size (25 kg) and chick weight (42 g) are assumptions in `config.yaml`, shown
  on screen. Estimates never raise alerts.
- **Highest and lowest weights** give a spread (highest − lowest, also as % of the
  average). It is not a CV, which would need every bird's weight.
- Average weight comes from a small sample on a farm scale, so it carries
  sampling and scale error.
- Dead birds are not weighed (see §8).
- Breed is sometimes unknown; those flocks are benchmarked against the mean of
  the two standards, labelled "reference only". From two weighings they get a
  **rough** sale forecast by scaling that mean, with a wide fixed range (±20%, a
  judgement in `config.yaml`, not a measured interval). Before that the app says how
  many more weigh-ins it needs.

## 5. Methods

### 5.1 Performance metrics (`flocksense/metrics.py`)

| Metric | Formula | Unit |
|---|---|---|
| Birds alive | `chicks_placed − Σ deaths` | birds |
| Livability | `birds_alive / chicks_placed × 100` | % |
| Weekly mortality | `deaths_w / birds_alive_at_start_of_week × 100` | % |
| Cumulative mortality | `Σ deaths / chicks_placed × 100` | % |
| Feed per bird | `cumulative feed / mean of weekly mid-point populations` | kg/bird |
| ADG | `ΔW / Δage × 1000`, between consecutive weighed weeks | g/bird/day |
| FCR | `cumulative feed / (birds_alive × avg_weight)` | kg/kg |
| EPEF | `livability × avg_weight / (age × FCR) × 100` | index |

**Feed per bird** divides by the average number of birds alive over the
period, using each week's mid-point `(start + end) / 2`. This assumes deaths
are spread evenly through the week.

### 5.2 Breed standard (`flocksense/standards.py`)

The breeder's table of expected body weight and cumulative feed by age is
interpolated with **PCHIP** (piecewise cubic Hermite interpolation). Unlike a
cubic spline, PCHIP cannot overshoot, so a rising table always gives a rising
curve. The code refuses to extrapolate beyond the table. Each weighed week is
reported as **% of standard** = `avg_weight / standard_weight(age) × 100`.
Tests check that every table's weight strictly increases and its feed never
decreases.

### 5.3 Forecasting sale weight (`flocksense/predict/`)

Both methods sit behind one function, `predict_sale_weight(flock, cutoff_week,
method)`, which sees only records up to the cutoff and returns a point
forecast, a 90% interval, the method used and the number of weighings used.
If a method cannot produce a trustworthy forecast, the function **falls back
to method 1 and reports why**.

**Method 1: breed-standard scaling (baseline).** For each weighed week,
`ratio_i = observed / standard(age)`. Ratios are combined as a
recency-weighted geometric mean (weights halve for each week before the
latest), and `forecast = ratio × standard(42 days)`. The interval is the 5th
to 95th percentile of this method's relative backtest residuals at the same
cutoff week; until 20 residuals exist it is a fixed ±10%, and the app says so.

**Method 2: Gompertz growth curve.** `W(t) = A · exp(−b · exp(−k·t))`, fitted
with `scipy.optimize.curve_fit`. *Design choice:* the day-0 weight is fixed at
the breed standard's hatch weight, so `b = ln(A / W₀)` and only `A` and `k`
are estimated. With three weighings this leaves one degree of freedom, so the
parameter uncertainty can be estimated (a free three-parameter fit to three
points cannot). Starting values come from a Gompertz fit to the breed standard;
`A` and `k` are bounded. The method requires at least 3 weighings, and it
rejects forecasts outside 50 to 150% of the standard. The interval comes from
a Monte Carlo of 2,000 draws from the fitted parameters' covariance (5th to
95th percentile).

The design leaves room for a third, machine-learning method (e.g. gradient
boosting on early-week features) once enough real flocks exist: it is one new
file that implements the `Predictor` protocol.

### 5.4 Alert rules (`flocksense/alerts.py`)

Thresholds live in `config.yaml`.

| Alert | Rule | Example message |
|---|---|---|
| Mortality spike | weekly deaths > 1% of birds alive, **or** > 2× the mean of earlier weeks (and ≥ 3 deaths) | "Deaths jumped in week 3: 14 birds died (1.4% of the flock). Check for heat stress, disease, or problems with water and feed." |
| Growth lag | weight < 90% of standard (high severity < 80%) | "Birds are growing slowly: in week 4 they weighed 0.95 kg, 84% of the 1.13 kg expected…" |
| Feed efficiency | FCR > standard-implied FCR × 1.10 | "Feed is not turning into weight well in week 5: 1.95 kg of feed per kg of bird, against about 1.62…" |

### 5.5 The app: growth first, everything else one tap away

Home answers the project's question at a glance: how big are my birds, are they
growing, and what will they weigh on selling day. The main panel shows today's
average weight, the gain since the last weighing and the gap to the breed target above a line-up of the flock's
life, one bird per week, drawn to scale by weight (`flocksense/ui/lineup.py`). Weeks
to come are shadows; only recorded or forecast weights get a number. Three tiles
follow: selling day, birds alive, feed eaten. They sit beside the panel on a laptop
and under it on a phone, with no scrolling on either. A coloured strip appears only
when the latest week has a problem to act on.

Scrolling down shows one bar per week (the birds in front, the breed target for that age in grey
behind, the expected selling weight last; the full growth curve is under "How we know"), the farmer's own records week by week with every gap named, and buttons
to save them. The switch for whose birds to show is at the top; model choices are folded
under "For experts" at the bottom, above a footer saying who built it and how it works. Tapping a panel or tile opens one short page with a picture and a "Do this"
list; sums, methods and assumptions sit there under "How we know". The wording is generated from the analysis by
`flocksense/ui/words.py`, which is unit-tested, so text and numbers cannot disagree.

## 6. Validation design (`flocksense/validate.py`)

A **leave-future-out backtest**: for every completed flock (one with a recorded
weight at sale age) and cutoffs of week 2, 3 and 4, forecast the 42-day weight
from weeks 1 to *cutoff* only, then compare it with the recorded weight.

- **MAE** (kg) and **MAPE** (%) measure accuracy.
- **90% interval coverage** is the share of flocks whose actual weight falls
  inside the interval. A calibrated interval covers about 90%.
- To avoid leakage, each flock's residual-based interval is built from the
  **other** flocks' residuals only (leave-one-flock-out).
- Synthetic and real flocks are **reported separately**, each with its number
  of flocks.

## 7. Results

### 7.1 Synthetic flocks (pipeline check, not evidence)

| Data | Method | Cutoff week | Flocks | MAE (kg) | MAPE (%) | 90% interval coverage (%) | Fallbacks |
|---|---|---:|---:|---:|---:|---:|---:|
| synthetic | Breed-standard scaling | 2 | 40 | 0.185 | 5.8 | 85 | 0 |
| synthetic | Breed-standard scaling | 3 | 40 | 0.169 | 5.3 | 85 | 0 |
| synthetic | Breed-standard scaling | 4 | 40 | 0.142 | 4.5 | 85 | 0 |
| synthetic | Gompertz growth curve | 2 | 40 | 0.185 | 5.8 | 85 | 40 |
| synthetic | Gompertz growth curve | 3 | 40 | 0.441 | 13.9 | 42 | 18 |
| synthetic | Gompertz growth curve | 4 | 40 | 0.299 | 9.5 | 42 | 11 |

_At week 2 every Gompertz request fell back to scaling (only 2 weighings), so
those rows are identical._

![MAPE by cutoff](figures/backtest_mape_by_cutoff.png)
![Coverage by cutoff](figures/backtest_coverage_by_cutoff.png)
![Predicted vs actual, week 3](figures/backtest_pred_vs_actual_week3.png)

**Reading.** The simple baseline is more accurate than the Gompertz model at
every cutoff, and its interval is close to calibrated (85% against a nominal
90%). The Gompertz model is less accurate and **overconfident**: its interval
covers fewer than half the flocks. Two reasons:

1. **Early points sit before the curve's inflection.** The curve's ceiling `A`
   is only weakly determined by weeks 1 to 4, so small weighing errors move the
   42-day forecast a lot.
2. **The parameter covariance from 3 to 4 points understates the real
   uncertainty.** The Monte Carlo interval reflects only curve-fit
   uncertainty, not flock-to-flock variation in growth after the cutoff.

**Caveat.** The synthetic flocks are generated from the same breed curve the
methods use, which flatters breed-standard scaling. These numbers show the
pipeline behaves sensibly; they do not answer the research question. For this
reason the app defaults to the method with the better backtest record, and the
default lives in `config.yaml` so it can follow the evidence.

### 7.2 Real flocks

_In progress: one flock from GK's Farm, not yet at selling age. With n = 1, results
will be reported as a single case study, not as an accuracy estimate._

## 8. Limitations

- **Small n.** One real flock cannot estimate accuracy, only illustrate it.
- **Self-reported records.** Feed and deaths are recorded by hand and may be
  rounded, estimated or entered late.
- **Scale accuracy and sampling.** Average weight comes from a small sample
  on a farm scale.
- **No dead-bird weights.** FCR divides feed by the weight of *surviving*
  birds only, so it is slightly higher than a mortality-corrected FCR,
  especially when mortality is high or late.
- **Breed uncertainty.** Chick strain is not always known; the averaged
  standard is a weaker benchmark.
- **Targets, not averages.** The breed tables show what is achievable under good
  management; Aviagen notes that average performance may be lower. A small farm
  below target is not necessarily doing badly.
- **Fixed thresholds.** Alert thresholds are reasonable defaults, not values
  validated on Nigerian farms.

## 9. Future work

- More farms and flocks, so accuracy can be estimated with confidence intervals.
- Automated weighing (load-cell platforms or computer vision) for more
  frequent, less biased weights.
- Environmental sensors (temperature, humidity) to explain growth lag and
  mortality.
- A machine-learning method (e.g. gradient boosting on early-week features)
  once there are enough real flocks; the `Predictor` interface is ready for it.
- Better early Gompertz forecasts: a prior on `A` and `k` from the breed
  standard (penalised or Bayesian fitting), and intervals calibrated from
  backtest residuals.
- A simple record-keeping app (offline-first, SMS or WhatsApp) so records
  arrive in this format at the source.

## 10. Running it

Requires Python 3.13.

```bash
git clone https://github.com/DCOVENANT001/FlockSense.git
cd FlockSense
python -m venv .venv
.venv\Scripts\activate            # Windows; on macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
pip install -e .

streamlit run app.py              # the app
pytest                            # the tests
ruff check . && ruff format --check .

python scripts/generate_synthetic.py   # rebuild the synthetic dataset
python scripts/run_backtest.py         # rebuild tables and figures in figures/
python scripts/build_notebook.py       # rebuild notebooks/analysis.ipynb
```

To analyse real records locally, put `flocks.csv` and `weekly_records.csv` in
`data/real/` (gitignored). The app and the backtest pick them up automatically.

Project layout, conventions and the full decision history are in
[`AGENTS.md`](AGENTS.md) and [`WORKLOG.md`](WORKLOG.md).

## 11. Author

**Covenant Ademola**, Animal Nutrition and Biotechnology graduate and AI automation engineer, Nigeria.

Licensed under the [MIT Licence](LICENSE).
