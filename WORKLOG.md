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
