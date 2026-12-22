# CLAUDE.md

Instructions for Claude when working in this repository.

**Start by reading `AGENTS.md`** (rules, repository map, conventions,
commands). Then skim the latest entries in `WORKLOG.md` to see where the work
stands. This file adds only what is specific to working with Claude.

## Who this is for

The project owner, Covenant Ademola (Animal Nutrition and Biotechnology
graduate, AI automation engineer, Nigeria), uses this repo as evidence for
master's applications in agri-tech and animal science. Professors may question
them about any line of it.

## How to work

- **Explain in plain English** what you built and why, and give a one or two
  sentence version they could say in an interview.
- **Stop and ask** for any real-world fact: breed-table values, farm details,
  consent status. Never fill one in from memory.
- **Keep docs current in the same change:** `WORKLOG.md` (what was done, the
  decision and the reason), `AGENTS.md` (if structure or conventions change),
  `README.md` (if methods or results change).
- Before saying something is done, run `pytest` and `ruff check .` and report the
  real output.
- Keep modules small and single-purpose; see "Code conventions" in `AGENTS.md`.

## Open items that need the owner

- Official breed-standard values (Aviagen Ross 308, Cobb-Vantress Cobb 500) to
  replace the placeholder CSVs in `data/breed_standards/`.
- GK's Farm (`GK_FARM_F1`, in `data/real/`): confirm placement date, breed, feed bag
  size and week 3 deaths; add each new week as one line in `weekly_records.csv`,
  then run `python scripts/publish_farm.py` so the online app gets it.
- Live app: https://flocksense.streamlit.app (redeploys on every push to `main`).
