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

## 2026-12-22: Step 8, first real farm (GK's Farm)

**Built**
- The first real flock, `GK_FARM_F1`, in `data/real/` (gitignored, so its numbers
  are not in this log either). Label: "Real farm data · GK's Farm, Nigeria".
- Schema: blank cells mean "not recorded"; new `cum_feed_bags`, `min_weight_kg`,
  `max_weight_kg`, `farm_name`, `location`, `start_date_confirmed`, `data_notes`.
- `flocksense/estimates.py`: estimated cumulative FCR from bag counts, and weight
  spread. An on-screen "What we assumed" list on every page.
- `tests/test_incomplete_records.py`, with made-up numbers only.

**Decisions**
- **Missing deaths are not zero.** Livability uses known deaths and says "at most";
  metrics that would be silently wrong are blank.
- **Estimates are kept apart from measurements** and never raise alerts, so an
  assumed bag size cannot cause a false alarm.
- **The bag total is a column of the weekly file,** not a separate file, so a new
  week stays a one-line append. It is never split into weeks.
- **No forecast for an unknown breed until three weighings.** Scaling a breed curve
  makes no sense without a breed. This applies to every unknown-breed flock.
- **The estimate's reference value uses the same formula** (feed per kg *gained*),
  so like is compared with like. It still rests on placeholder breed curves.
- Vaccines are kept in the weekly `notes`; there is no health-event table yet.

**Interview line:** "The first real farm's records had gaps, so I built the system to
say 'not recorded' and list its assumptions instead of filling gaps with guesses."

---

## 2026-12-22: Step 9, one-glance redesign

**Built**
- Home is now one message, one picture and three numbers. The practice/real badge,
  cards, chips and warning list are gone. The size page is merged into weight.
- `ui/art.py` draws a bird that grows with the flock. New colours and font.
- "More" (flock, downloads, settings) and "How we know" (sums, assumptions) are
  closed by default. The app opens on the real farm when this computer has one.

**Decisions**
- **One message, not a list.** The missing count comes first, then the worst warning
  from the latest week, then good news. Older warnings stay on their own page.
- **The label is now the flock's name.** Synthetic flocks are always titled "Practice
  flock"; the word "synthetic" stays in the flock chooser, reports and file names.
- **Key doubts stay in view** ("… or more died", "Estimate, if one bag is
  25 kg", "Reference only"); the full assumption list is one tap away.

**Interview line:** "I cut the home screen to what a farmer needs in five seconds: is
my flock fine, and what should I do. The science is one tap behind it."

---

## 2026-12-22: Step 10, growth first, and a real laptop layout

**Why:** the owner pointed out that Step 9 opened with a missing death count, and was a
phone column on a laptop. Neither says what FlockSense is about.

**Built**
- Main panel: today's weight, the gain since the last weighing, and a line-up of birds
  from chick to selling day, sized by weight (`ui/lineup.py`).
- Three tiles (selling day, birds alive, feed): beside the panel on a laptop, below it
  on a phone. Inside pages keep a narrow, readable width.

**Decisions**
- **Replaces Step 9's "missing count comes first".** A gap is now a short note on the
  birds tile. A real problem in the latest week shows as a strip above the panel.
- **Shadows, not numbers, for weeks to come.** Their size borrows the normal weight;
  only a real forecast gets a figure, otherwise "?".
- **Growth and feed warnings need a known breed,** since "too small" means nothing
  when we do not know what the bird should weigh.

**Interview line:** "The first thing a farmer sees is their birds growing towards
selling day, because that is the question FlockSense exists to answer."

---

## 2026-12-22: Step 11, the settings sheet

**Built**
- "More" is now "Settings": a narrow white sheet with one switch (Real farm, Practice,
  Add files, Type in), "Save report" and "Save numbers". The week slider, forecast
  method and weekly table are folded under "For experts".
- The hand-entry form asks five plain questions. Flock and farm codes are filled in
  behind the scenes, and the farm name typed in becomes the dashboard title.

**Decisions**
- **Friendly names on screen, ids in the data.** Practice flocks show as "Practice flock
  1"; the flock menu is hidden when there is only one flock.
- **The switch is a normal radio button, restyled,** so keyboards and screen readers
  still work and one option is always chosen.
- **Hand-entered breed now starts at "Not sure"** (it was Ross 308), so nobody gets a
  breed comparison they did not ask for.

---

## 2026-12-22: Step 12, a readable weekly table

- The raw metrics grid (`birds_alive_start`, `livability_pct`...) is replaced by "Week by
  week": weight, feed, died, alive. Gaps say "not recorded"; after a missing death count
  "alive" reads "or fewer". Every calculated metric is still in the "Save numbers" file.
- The save buttons sit under the table they save.
- **Practice is off the switch when this computer has real farm data.** It stays where
  there is none, because the public web version has only practice flocks to show.

---

## 2026-12-22: Step 13, everything in the open

- The "Settings" fold is gone. Home now scrolls: dashboard, growth graph beside the
  weekly table (stacked on a phone), save buttons, whose birds, then "For experts".
- **The growth graph is back on home.** Since Step 9 it was only on the weight page, but
  growth against normal is the core of the project. Both screens share one function.
- The "Whose birds?" switch is hidden on inside pages but still drawn there, because
  Streamlit forgets a choice that is not drawn. A test covers this.

---

## 2026-12-22: Step 14, a growth graph anyone can read

- The curve is replaced by one bar per week with the weight written on it. Grey behind is
  normal for that age, so "taller than grey" means ahead. No axis and no days to convert.
- Weeks nobody weighed say "not weighed"; selling day shows an expected bar only when
  there is a real forecast, otherwise "?".
- The growth curve is still on the weight page under "How we know", for anyone who wants
  to see the shape and the forecast path.

---

## 2026-12-22: Step 15, online, with a real farm

- Live at https://flocksense.streamlit.app (Streamlit Community Cloud).
- GK's Farm's numbers are public, **with the farmer's agreement as reported by the
  owner**, so the online app opens on a real flock instead of practice data.
- **Published by allow-list** (`flocksense/publish.py`): named flocks and named columns
  only. Notes are never copied, because free text can hold anything. A test checks the
  committed files hold nothing else.
- This computer still reads the private records first.

**Interview line:** "Raw farm records never leave my machine. A script publishes only
the numbers the farmer agreed to, and a test fails if anything else gets in."

---

## 2026-12-22: Step 16, official breed charts and a selling weight

- **Official targets replace the stand-ins** (Ross 308 and Cobb 500, both 2022; the owner
  approved using them). The stand-ins were far too low, so the live app had been showing a
  flock as bigger than "normal" when it was below target. The word is now "breed target",
  because the charts show what good management can reach, not an average.
- **Synthetic data, backtest and notebook rebuilt** on the new curves. Same conclusion,
  stronger: scaling beats Gompertz, whose interval covers fewer than half the flocks.
- **Rough estimate for an unknown breed**: scale the mean of the two breeds from two
  weigh-ins, with a fixed ±20% range. Rejected: counting the chick weight as a third
  Gompertz point. The curve already starts there, so two weigh-ins fit it exactly and
  leave nothing to judge the error with.
- **The chosen method is now always used.** Before, "For experts" was ignored when the
  breed was unknown.
- Home: gap to target in the main panel, "Whose birds?" at the top, a subtitle, deaths by
  week, and a footer with who built it and the method. "Type in" starts at 100 chicks and
  keeps a week that has only a weight.

**Interview line:** "With two weigh-ins I don't pretend to fit a growth curve. I scale the
official breed targets, show a wide range, and say it is rough."

---

## Open items (need the owner)

1. Done: official breed-standard tables.
2. GK's Farm: confirm placement date, breed, bag size and week 3 deaths; keep the
   farmer's written agreement to use the records and show the farm's name.
3. Done: GitHub repo and live app.
4. README "Owner to add/confirm" items in §2.
5. Decide whether to improve early-week Gompertz (prior from the breed standard,
   residual-calibrated intervals). Listed in Future work.
6. Optional side task: re-analysis of the undergraduate thesis data (WAD goats,
   ANOVA, Tukey HSD) in a separate notebook. Needs the thesis data file.
