# AGENTS.md: how to work on FlockSense

This file is for anyone changing the code, human or AI. Read it before your
first change. Project context is in `README.md`; the history of decisions is
in `WORKLOG.md`.

## What this project is

A small, research-grade data product. Its records will be read by professors.
**Correctness, clarity and honest validation matter more than features.**

## Non-negotiable rules

1. **Never invent farm data or breed-standard numbers.** If a real-world value is
   needed (a breed-table value, a farm detail), stop and ask the project owner.
2. **Synthetic data is for tests and demos only,** and it is always labelled:
   `synthetic` in the file name, `is_synthetic = true` in the data, a banner in
   the UI and a note in the README.
3. **Real farm data never enters git.** It lives in `data/real/`, which is
   gitignored. Only anonymised farm codes (`FARM_A`) are used.
4. **Placeholder breed standards must say so.** Their `source` column starts with
   `PLACEHOLDER`; the loader flags them, and the UI shows a warning.
5. **Every threshold lives in `config.yaml`,** never as a literal in the code.

## Repository map

```
app.py                     Streamlit entry point (thin: wires UI sections together)
config.yaml                All thresholds and model settings
flocksense/                The library. No Streamlit imports outside flocksense/ui/
  schemas.py               Data contracts + human-readable validation errors
  dataset.py               FlockData / Dataset, CSV loading
  config.py                Typed loading of config.yaml
  paths.py                 Repo-relative paths
  metrics.py               Livability, mortality, feed/bird, ADG, FCR, EPEF
  standards.py             Breed curves, PCHIP interpolation, % of standard
  growth.py                Gompertz function and curve fitting
  predict/                 Sale-weight forecasting (one interface, pluggable methods)
    base.py                Prediction result, Method enum, Predictor protocol
    curve_scaling.py       Method 1: scale the breed standard
    gompertz.py            Method 2: Gompertz fit + Monte Carlo interval
    calibration.py         Empirical intervals from backtest residuals
    api.py                 predict_sale_weight() and the method registry
  alerts.py                Rule-based, explainable warnings
  validate.py              Leave-future-out backtest
  backtest_plots.py        Static figures for the README
  synthetic.py             Reproducible synthetic flocks
  report.py                One-page CSV / PDF flock report
  ui/                      Streamlit components (charts, cards, inputs)
data/
  breed_standards/         <breed>.csv (placeholders until official values arrive)
  templates/               Blank CSV templates + column guide
  synthetic/               Generated synthetic data (committed, labelled)
  calibration/             Residuals saved by the backtest, used for intervals
  real/                    Real farm data, GITIGNORED
scripts/                   Command-line entry points (generate data, run backtest)
notebooks/analysis.ipynb   Walk-through analysis for the README
figures/                   Backtest tables and figures (generated)
tests/                     pytest suite, one test file per module
```

## Code conventions

- Python 3.13. Format and lint with `ruff`. Type hints on all public functions.
- **Docstrings state units and the formula.** Column names carry units
  (`avg_weight_kg`, `adg_g_per_day`).
- One module, one job. If a file goes past ~250 lines or mixes concerns, split it.
- Core functions are pure: data in, data out, no file I/O, no global state.
  I/O happens in `dataset.py`, `scripts/` and `app.py`.
- Streamlit is imported only in `app.py` and `flocksense/ui/`.
- Prefer clear vectorised pandas over clever code. Explain non-obvious maths in
  a comment.

## Adding a prediction method (e.g. the future ML model)

1. Create `flocksense/predict/<name>.py` with a class that satisfies the
   `Predictor` protocol in `base.py` (`name` plus `predict(context) -> Prediction`).
2. Add a value to `Method` and register the class in `api.py`'s `_REGISTRY`.
3. Add tests in `tests/test_predict_<name>.py`, including its fallback path.
4. The backtest picks it up automatically. Report results honestly in the README.

## Commands

```bash
python -m venv .venv && .venv/Scripts/activate      # Windows (use bin/activate on Linux/macOS)
pip install -r requirements-dev.txt
pytest                                              # all tests
ruff check . && ruff format --check .               # lint
python scripts/generate_synthetic.py                # rebuild data/synthetic/
python scripts/run_backtest.py                      # tables + figures into figures/
streamlit run app.py                                # the app
```

## Commits

Small and logical, imperative mood (`Add Gompertz fallback for non-convergence`).
Update `WORKLOG.md` in the same commit as any meaningful decision.
