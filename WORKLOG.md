# WORKLOG

A dated record of what was built, what was decided and why. Newest entries go
at the bottom. Each entry ends with an "Interview line": the one or two
sentences to use if asked about it.

---

## 2026-12-21: Step 1a, scaffold and data contracts

**Built**
- Repo skeleton following the spec's layout, plus `AGENTS.md`, `CLAUDE.md` and
  this worklog.
- `config.yaml` holding every threshold, loaded through typed pydantic models
  (`flocksense/config.py`) that reject unknown keys and impossible values.
- `flocksense/schemas.py`: pydantic models for `flocks.csv` and
  `weekly_records.csv`, plus table-level checks (unique IDs, no skipped weeks,
  deaths ≤ chicks placed, every flock_id known).
- `flocksense/dataset.py`: `Dataset` and `FlockData`, the objects the rest of
  the code works on. `FlockData.up_to_week()` hides future weeks for backtesting.
- Blank CSV templates and a column guide in `data/templates/`.

**Decisions**
- **Python 3.13** everywhere (local, CI, Streamlit Cloud). It is the newest
  version the whole scientific stack and the host fully support; 3.14 and 3.15
  exist but are newer than we need. Same version everywhere means no "works
  on my machine" differences.
- **Errors are collected, not raised one at a time,** and phrased for a farmer
  ("Row 4, column 'deaths' must be 0 or more (you entered '-2')."). A farmer who
  uploads a file should be able to fix everything in one go.
- **Missing weeks are an error; missing weights are not.** Cumulative feed and
  FCR need every week's feed, but farmers often skip weighing, so
  `avg_weight_kg` is optional.
- **CSV cells are read as text** and parsed by pydantic, so `"5.5"` in a
  whole-number column is reported instead of being silently rounded.
- **The `predict` module is a package** (`flocksense/predict/`) instead of one
  file, so each method lives in its own file and an ML method can be added
  later without touching the others. `from flocksense.predict import
  predict_sale_weight` still works as the spec describes.
- **The templates hold headers only,** with no example rows, so there are no
  made-up numbers in them.

**Interview line:** "Every input passes through a typed data contract that
reports all problems in plain English at once, because the people uploading
are farmers, not data engineers."

---

## 2026-12-21: Step 1b, metrics

**Built** `flocksense/metrics.py`: pure, vectorised functions for birds alive,
livability, weekly and cumulative mortality, cumulative feed per bird, ADG,
FCR and EPEF, with a hand-computed test for every formula.

**Decisions**
- **Feed per bird divides by the average birds alive,** using each week's
  mid-point population `(start + end) / 2`. Dividing by birds placed would
  understate it; dividing by birds alive today would overstate it.
- **FCR uses only surviving birds' weight.** Dead birds are not weighed, so
  their feed counts but their weight does not. This inflates FCR slightly,
  which the README states as a limitation.
- **Weight-based metrics are NaN on unweighed weeks,** never interpolated.

**Interview line:** "The metrics are pure functions tested against a flock I
computed by hand, and every convention, like excluding dead-bird weight from
FCR, is written in the docstring with its known bias."

---

## 2026-12-21: Step 2, breed standards and the Gompertz model

**Built**
- `flocksense/standards.py`: loads `<breed>.csv`, checks that weight strictly
  increases and feed never decreases, interpolates with PCHIP, refuses to
  extrapolate, averages standards for `unknown` breed, `pct_of_standard()`.
- `flocksense/growth.py`: the Gompertz function, a free three-parameter fit
  (for breed tables) and a hatch-anchored two-parameter fit (for flocks).
- `scripts/make_placeholder_standards.py` and PLACEHOLDER CSVs for both breeds.

**Decisions**
- **PCHIP, not a cubic spline,** because PCHIP cannot overshoot: a rising table
  gives a rising curve, with no invented dips.
- **Placeholder standards are clearly fake:** made-up round Gompertz parameters,
  *identical* for both breeds, `source` starting with `PLACEHOLDER`. No
  Aviagen or Cobb numbers were typed from memory. **Waiting on the owner** for
  the official tables.
- **Anchored Gompertz for flocks (a deviation from the spec, made on purpose).**
  With 3 weighings, a 3-parameter fit has zero degrees of freedom, so its
  uncertainty cannot be estimated. Fixing the day-0 weight at the breed
  standard's hatch weight (`b = ln(A / W0)`) leaves 2 free parameters, so the
  fit is stable and the Monte Carlo interval is meaningful.
- **Refuse to extrapolate** past the breed table's age range instead of guessing.

**Interview line:** "I benchmark against the breed standard using monotone
PCHIP interpolation, and I fit a Gompertz curve with the hatch weight fixed, so
that three farm weighings are enough to estimate both the curve and its
uncertainty."

---

## 2026-12-21: Step 3, sale-weight prediction

**Built** `flocksense/predict/`, a package with one file per concern:
`base.py` (shared types and the `Predictor` protocol), `curve_scaling.py`,
`gompertz.py`, `calibration.py` (empirical intervals) and `api.py`
(`predict_sale_weight` plus the method registry).

**Decisions**
- **One interface, a registry and automatic fallback.** Callers ask for a
  method; if it cannot give a trustworthy answer it raises
  `PredictionUnavailable("reason")`, and the API falls back to curve scaling
  and *records the reason*. Adding the future ML model means one new file and
  one registry line.
- **Curve scaling averages ratios on the log scale with recency weights**
  (half-life of 1 week), so 10% over and 10% under cancel out and the latest
  weighing counts most.
- **Gompertz safeguards:** at least 3 weighings, bounded parameters started from
  the breed-standard fit, rejection if the forecast falls outside 50 to 150% of
  the standard, and a Monte Carlo interval from 2,000 parameter draws.
- **Intervals always say where they came from:** a backtest-derived interval
  names its data source; the fixed ±10% fallback says that it is a fixed value.

**Interview line:** "Both methods sit behind one interface with automatic,
explained fallback, so a farmer always gets a forecast and is told which
method produced it and why."

---

## 2026-12-21: Step 4, alerts and backtest

**Built**
- `flocksense/alerts.py`: three threshold rules (mortality spike, growth lag,
  feed efficiency) that return `{week, type, severity, message}` in farmer language.
- `flocksense/validate.py`: a leave-future-out backtest at cutoffs 2, 3 and 4,
  with MAE, MAPE and 90% coverage per data source, method and cutoff.
- `flocksense/backtest_outputs.py` and `scripts/run_backtest.py`: CSV and
  Markdown tables and PNG figures in `figures/`; residuals saved for the app.

**Decisions**
- **Leave-one-flock-out intervals in the backtest.** A flock's curve-scaling
  interval is built from the *other* flocks' residuals only, so no flock grades
  its own interval.
- **A minimum count for the "2× trailing mean" mortality rule** (3 deaths),
  so 2 deaths after a week of 0 is not called a spike. This is in `config.yaml`.
- **Synthetic and real results are never pooled** in the tables.

**First result (synthetic, 40 flocks; a pipeline check, not evidence):**
breed-standard scaling had 4.5 to 5.8% MAPE with 85% interval coverage.
Gompertz was *worse*: 7.8 to 10.4% MAPE, and its Monte Carlo interval covered
only 52 to 55%, so it is overconfident. This is a genuine finding: extrapolating
an S-curve from points before its inflection is unstable, and the parameter
covariance from 3 to 4 points understates the real uncertainty. It is reported
as it is, not tuned away. The README discusses it, and an improvement is noted
as an option for the owner to decide on.

**Interview line:** "I tested the forecasts the way they'd be used, predicting
sale weight from only the first 2 to 4 weeks, and the simple breed-scaling
baseline beat the Gompertz model, which tells me early-week curve fitting
needs prior information before it can be trusted."

---

## 2026-12-21: Steps 5 and 6, app, CI, README and notebook

**Built**
- `app.py` (thin) plus `flocksense/ui/` (data sources, page sections, Plotly
  charts) and `flocksense/analysis.py`, which bundles metrics, forecast and
  alerts so the app, the report and the notebook always agree.
- `flocksense/report.py`: one-page CSV and PDF report, labelled SYNTHETIC
  and PLACEHOLDER where they apply.
- `.github/workflows/ci.yml`: ruff, pytest, and a guard that fails if real farm
  data is ever tracked in git.
- `README.md` written as a short research paper; `notebooks/analysis.ipynb`
  generated and executed by `scripts/build_notebook.py`.

**Decisions**
- **The app defaults to the method that validated best** (curve scaling), set in
  `config.yaml`. Checking the running app showed why: from week 3, Gompertz
  forecast 3.40 kg (3.29 to 3.44) for a flock that reached 2.72 kg. Showing
  farmers a confidently wrong number by default would be irresponsible.
- **Mobile-first by testing on a 375 px viewport,** which led to hiding the
  Plotly toolbar (it covered the titles) and Streamlit's developer menu.
- **A smoke test of the app found a real bug:** submitting the hand-entry form
  with no weeks crashed the app. It now explains what is missing.
- **The notebook is generated from a script,** so its source is reviewable in
  git and its outputs always come from the current code.
- **The README leaves slots for facts it must not invent** (Nigerian
  production statistics, how buyers price birds), marked "Owner to add/confirm".

**Interview line:** "I let the backtest choose the app's default method; when
the evidence showed the curve model was overconfident, the simpler method
became the default, and the README says exactly why."

---

## 2026-12-21: Step 7, farmer-first redesign of the app

**Built**
- Three design directions on a design canvas. The owner chose A (clean
  dashboard) plus C (plain-words explanations), with C's pages one tap away from
  A's cards, and asked for everyday words throughout.
- The Streamlit app rebuilt to match. `app.py` stays thin; `flocksense/ui/` now
  has `words.py` (sentences and verdicts), `svg.py` (charts), `html.py` (card
  pieces), `theme.py`, `palette.py`, `nav.py`, `controls.py` and `views/` (one
  module per screen). The old `sections.py` and `charts.py` are gone, and so is
  the Plotly dependency.
- New tests in `tests/test_ui_words.py` and a rewritten `tests/test_app.py` (105 in all, up from 82),
  including one that taps each card and checks its explanation opens and the
  back link returns. 105 tests pass; ruff is clean.

**Decisions**
- **Plain words over technical terms on the main screen.** "Feed to grow 1 kg"
  instead of FCR, "about 4 in every 100" instead of 4.0% mortality, "size
  compared with normal" instead of % of breed standard. The terms are still in
  the PDF report, the weekly table and "Details for experts".
- **The wording is generated and tested, not typed into the page,** so the
  sentences follow the data and the `config.yaml` thresholds (for example, the
  headline only says "doing well" when the latest week has no serious alert).
- **The whole card is the tap target:** a real button laid invisibly over each
  card, so it works with touch, mouse, keyboard and screen readers.
- **The current screen lives in the URL (`?view=weight`)** so pages can be
  shared and a refresh keeps the place, while uploads and settings survive
  moving between screens. Hand-entered data is now kept too (before, any later
  click lost it).
- **SVG charts instead of Plotly:** they look the same on every phone and do not
  fight the card's tap target. Streamlit's `st.html` strips inline SVG, which a
  check in the browser caught, so charts are embedded as images.
- The synthetic label became a header pill ("Practice data · synthetic, not a
  real farm") plus a footer sentence on every screen. The placeholder-standard
  warning moved to the footer of every screen.

**Interview line:** "The home screen gives a farmer the answer in a few big
numbers, and any number they tap explains itself in plain words with what to do
next; the sentences are generated from the analysis and unit-tested, so they
can't drift from the numbers."

---

## Open items (need the owner)

1. Official breed-standard tables (Ross 308, Cobb 500), transcribed into
   `data/breed_standards/`, then regenerate the synthetic data, backtest and notebook.
2. FARM_A's real flock in `data/real/` (consent confirmed, anonymised).
3. Create the GitHub repo, push, and deploy on Streamlit Community Cloud
   (owner's accounts); add the live link to the README.
4. README "Owner to add/confirm" items in §2.
5. Decide whether to improve early-week Gompertz (prior from the breed standard,
   residual-calibrated intervals). Listed in Future work.
6. Optional side task: re-analysis of the undergraduate thesis data (WAD goats,
   ANOVA, Tukey HSD) in a separate notebook. Needs the thesis data file.
