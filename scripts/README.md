# scripts/

Command-line entry points. Run them from the repository root with the virtual
environment active. Each script is a thin wrapper; the logic lives in `flocksense/`.

| Script | What it does | Writes |
|---|---|---|
| `make_placeholder_standards.py` | Writes clearly labelled PLACEHOLDER breed curves | `data/breed_standards/*.csv` |
| `generate_synthetic.py` | Generates the seeded SYNTHETIC demo flocks | `data/synthetic/` |
| `publish_farm.py` | Copies agreed farm numbers (never notes) out of the private records | `data/public/` |
| `run_backtest.py` | Leave-future-out backtest (synthetic + local real data) | `figures/`, `data/calibration/residuals.json` |
| `build_notebook.py` | Builds and executes the analysis notebook | `notebooks/analysis.ipynb` |

Order after changing the breed standards: `generate_synthetic.py`, then
`run_backtest.py`, then `build_notebook.py`, then update §7 of the README.
