# PROGRESS

Project: Causal Impact and Experiment Design Using Difference-in-Differences
(Agmarknet onion export-policy evaluation). Spec: `docs/spec.md` (section 15 overrides 1–14).

The project is built in the workspace root (it already holds `docs/spec.md` and `data/raw/`),
rather than a nested `causal-impact-did-analysis/` folder, because section 15 says to build
around the existing workspace.

## Phase plan

| # | Phase | Status |
|---|-------|--------|
| 0 | Scaffold: git init, `.gitignore`, `.venv` (Python 3.12), dependencies, repo structure | in progress |
| 1 | Data profiling of ALL raw files (columns, dates, coverage, markets, spellings, grades, duplicates, prices, units, April 2024 gap) | pending |
| 2 | Data pipeline: ingestion, parsing, market-alias mapping (reviewable, uncertain merges flagged), commodity standardisation, dedup, outliers, unit handling, panel construction, coverage report | pending |
| 3 | Intervention research + selection scoring (8 criteria) → `docs/RESEARCH_DESIGN.md` pre-registration; commit "Pre-register research design" BEFORE any outcome regression | pending |
| 4 | EDA figures (trends, treated vs control, pre/post, distributions, missingness, market variation, seasonality) | pending |
| 5 | Estimation: baseline 2x2 DiD, TWFE, clustered SE, event study, permutation/placebo inference, wild cluster bootstrap | pending |
| 6 | Robustness: alternative controls, windows, placebo dates, transformations, exclusions, clustering sensitivity, pre-trend tests | pending |
| 7 | Tests (pytest): panel, treatment, time indicators, validation, missing values, simulated known-effect recovery | pending |
| 8 | Notebooks, docs (7 files), README with exact reproduction commands | pending |
| 9 | Final checks, `git ls-files` safety grep, create PRIVATE GitHub repo `agmarknet-policy-impact-did`, push | pending |

## Log
