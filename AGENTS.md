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
3. **Raw farm records never enter git.** They live in `data/real/`, which is
   gitignored. Only `scripts/publish_farm.py` may copy numbers out, to `data/public/`,
   and only for flocks whose farmer agreed (`privacy.public_flocks`). Never copy its numbers into tests, docs or commit messages. Name a
   farm only if it agreed; otherwise use a code (`FARM_A`).
4. **Breed standards are transcribed from the breeder's own document and cited** in the
   `source` column, with the numbers checked by eye against the page. A stand-in must have
   a `source` starting with `PLACEHOLDER`; the loader flags it and the UI warns.
5. **Blank means "not recorded", never zero.** Figures that need an assumed value
   (`assumptions` in `config.yaml`) go in `estimates.py`, are labelled "estimate",
   list their assumptions on screen, and never raise alerts.
6. **Every threshold lives in `config.yaml`,** never as a literal in the code.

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
  analysis.py              analyse_flock(): metrics + forecast + alerts in one bundle
  estimates.py             Feed estimate from bag counts; weight spread (assumption-based)
  validate.py              Leave-future-out backtest (logic only)
  backtest_outputs.py      Backtest tables (CSV/Markdown) and figures (PNG)
  synthetic.py             Reproducible synthetic flocks
  publish.py               Allow-list of what may be made public
  report.py                One-page CSV / PDF flock report
  ui/                      Streamlit UI (dashboard led by growth + one short page per subject)
    words.py               Numbers -> plain sentences and verdicts (Streamlit-free, tested)
    svg.py                 Weight and deaths charts as SVG strings (Streamlit-free, tested)
    html.py                Building blocks; escapes user text (Streamlit-free, tested)
    lineup.py              One step per week, for the line-up of birds and the growth bars
    art.py                 The chick, the hen, their shadows, and the icons
    palette.py             The app's colours (one job each)
    theme.py               Stylesheet; makes whole blocks tappable
    nav.py                 Screen in the URL (?view=), tap_card(), back link
    controls.py            "Whose birds?" (top of home) and "For experts" (bottom); hidden inside
    about.py               Footer: who built it, links, method
    data_sources.py        Real farm (private, else public) / upload / hand entry / practice
    views/                 home.py, weight.py, birds.py, feed.py; RENDERERS map
data/
  breed_standards/         <breed>.csv (official 2022 targets, cited)
  templates/               Blank CSV templates + column guide
  synthetic/               Generated synthetic data (committed, labelled)
  calibration/             Residuals saved by the backtest, used for intervals
  real/                    Raw farm records, GITIGNORED
  public/                  Agreed farm numbers for the online app (committed, generated)
scripts/                   Command-line entry points (see scripts/README.md)
notebooks/analysis.ipynb   Generated by scripts/build_notebook.py; edit the script, not the notebook
.github/workflows/ci.yml   Lint + tests + "no real data in git" guard on Python 3.13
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
- App text is for farmers: everyday words, the answer first (see `ui/words.py`).
  Home leads with growth, never with deaths or missing data; then three tiles. That
  first view must fit a phone and a laptop without scrolling. Below it, in the open:
  growth graph, weekly table, save buttons, whose birds. No fold except "For experts". Flock ids, file names
  and model settings never show outside "For experts". Workings and assumptions go under "How we know".
- `st.html` strips inline `<svg>`: pass charts and icons through `html.image()`.
- Each home block opens its page through `nav.tap_card()` (an invisible
  real button over the block, so touch, keyboard and screen readers all work).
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
python scripts/build_notebook.py                    # rebuild + execute the notebook
streamlit run app.py                                # the app
```

## The evidence loop

The app's default forecast method (`defaults.app_method` in `config.yaml`) must
be the method with the best backtest results. Whenever data or methods change:
re-run the backtest, update §7 of the README, and revisit that default.

## Commits

Small and logical, imperative mood (`Add Gompertz fallback for non-convergence`).
Update `WORKLOG.md` in the same commit as any meaningful decision.
