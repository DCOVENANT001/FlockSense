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
