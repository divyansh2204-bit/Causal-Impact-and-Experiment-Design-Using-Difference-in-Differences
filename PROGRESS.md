# PROGRESS

Project: Causal Impact and Experiment Design Using Difference-in-Differences
(Agmarknet onion export-policy evaluation). Spec: `docs/spec.md` (section 15 overrides 1–14).

The project is built in the workspace root (it already holds `docs/spec.md` and `data/raw/`),
rather than a nested `Causal-Impact-and-Experiment-Design-Using-Difference-in-Differences/` folder, because section 15 says to build
around the existing workspace.

## Phase plan

| # | Phase | Status |
|---|-------|--------|
| 0 | Scaffold: git init, `.gitignore`, `.venv` (Python 3.12), dependencies, repo structure | done |
| 1 | Data profiling of ALL raw files (columns, dates, coverage, markets, spellings, grades, duplicates, prices, units, April 2024 gap) | done |
| 2 | Data pipeline: ingestion, parsing, market-alias mapping (reviewable, uncertain merges flagged), commodity standardisation, dedup, outliers, unit handling, panel construction, coverage report | done |
| 3 | Intervention research + selection scoring (8 criteria) → `docs/RESEARCH_DESIGN.md` pre-registration; commit "Pre-register research design" BEFORE any outcome regression | done |
| 4 | EDA figures (trends, treated vs control, pre/post, distributions, missingness, market variation, seasonality) | done |
| 5 | Estimation: baseline 2x2 DiD, TWFE, clustered SE, event study, permutation/placebo inference, wild cluster bootstrap | done |
| 6 | Robustness: alternative controls, windows, placebo dates, transformations, exclusions, clustering sensitivity, pre-trend tests | done |
| 7 | Tests (pytest): panel, treatment, time indicators, validation, missing values, simulated known-effect recovery | done |
| 8 | Notebooks, docs (7 files), README with exact reproduction commands | done |
| 9 | Final checks, `git ls-files` safety grep, create PRIVATE GitHub repo `Causal-Impact-and-Experiment-Design-Using-Difference-in-Differences`, push | done |

## Log

### 2026-11-25 — Phases 0–2
- Scaffold, `.venv` (Python 3.12.16), dependencies (`requirements.txt`, `requirements-lock.txt`).
- Profiling findings (all files re-profiled; outputs in `results/profiling/`):
  - **Bengaluru file actually starts 2026-04-01** (not 2025-01-01) → no pre-period for any candidate event; excluded.
  - April 2024 is thin in every district: Nashik 38.5% of the other-month mean (onion code 23: 24%), Pune 71.5%, Kolar 88%. Nashik has near-zero reporting on 14 and 16–18, 20–21 Apr 2024. Spec's "133 onion rows" = 100 Onion + 33 Onion Green.
  - Market renaming: old names until ~4 Nov 2025; `X APMC` 1 Nov 2025–2 Sep 2026; `APMC X ` and trailing-space old names from 1 Aug 2026 → duplicate reports in overlaps. Explicit alias table `configs/market_aliases.csv` (171 raw names → 69 canonical; 8 uncertain names kept unmerged); evidence in `results/profiling/alias_overlap_checks.csv`.
  - Grade labels switch FAQ → Local mostly Jan–Feb 2025 (reporting change; absorbed by market×week FE in the commodity-comparison design).
  - Leafy vegetables / radish priced per bundle or mixed units → excluded (never mixed with Rs/quintal). One onion modal of Rs 917,588,483 flagged.
- Pipeline: `scripts/run_pipeline.py` → `data/processed/weekly_panel.csv.gz`, event panels for primary/secondary/placebo-year windows.
- External research: verified the three candidate onion export policy dates; found concurrent shocks (Bangladesh stopped importing Indian onion after 2 Mar 2025 until ~17 Aug 2025; PSF buffer procurement 2025; buffer retail sale from 5 Sep 2024).
- Next: write and commit `docs/RESEARCH_DESIGN.md` (pre-registration) BEFORE any outcome regression.

### 2026-11-25 — Phase 3 (pre-registration)
- `docs/RESEARCH_DESIGN.md` committed as "Pre-register research design" before any outcome regression.
- Primary: 1 Apr 2025 duty withdrawal; onion vs 22 comparison vegetables in the same markets; commodity×market×week log price; unit FE + market×week FE; primary inference = placebo-commodity randomisation inference. Secondary: 13 Sep 2024 duty cut. Placebo year 2026.
- Next: estimators + simulation tests (Phase 5/7), then EDA, results, robustness.

### 2026-11-25 — Phases 4–7 (session resumed after usage-limit stop)
- Resume check: git log shows "Pre-register research design" (8871767) BEFORE any outcome regression. No real-data regression was run before it (estimator code was written after it and tested on SIMULATED data only). No deviation from the pre-registration order.
- Monte Carlo (`scripts/run_simulation.py`, 200 reps × τ∈{0, 0.10}) had completed before the stop; outputs verified complete (400 draws) and committed.
- EDA (`scripts/run_eda.py`): 9 figures + descriptive tables.
- Analysis (`scripts/run_analysis.py`, ~7 s): main estimate −0.852 log points (−57%), RI p = 0.043 (= min attainable, J = 22); pre-trend RI p = 0.78 (clustered Wald rejects; known over-rejection); placebo year 2026 +0.358 (RI p 0.29); exposure (Nashik) −0.23, RI p 0.12; secondary Sep-2024 +0.43, RI p 0.12, pre-trend RI p 0.08. Only 13/30 onion units identify β under market×week FE.
- Tests: 39 passing.
- Next: notebooks, 6 remaining docs, README, final push.

### 2026-11-25 — Phase 8
- 4 executed notebooks (`scripts/build_notebooks.py`); notebook 03 re-estimates live and matches `results/`.
- Docs: ARCHITECTURE, PROJECT_EXPLANATION, STATISTICAL_ASSUMPTIONS, RESULTS_INTERPRETATION, INTERVIEW_PREPARATION (30 Qs), IMPLEMENTATION_REPORT (incl. pre-registration audit); dated deviations (all additions) appended to RESEARCH_DESIGN §12; README with reproduction commands.
- Full rerun (pipeline → EDA → analysis) is deterministic: panels byte-identical after decompression; summary.json differs only in runtime.
- Side effect outside repo: `ipykernel install --user` registered kernelspec `python3` → this `.venv` (~/Library/Jupyter/kernels/python3). Renamed later; see below.

### 2026-11-25 — Phase 9
- Safety grep `git ls-files | grep -Ei 'data/raw|(^|/)\.env$|\.venv'` printed nothing.
- Repo name was free; created PRIVATE repo https://github.com/divyansh2204-bit/Causal-Impact-and-Experiment-Design-Using-Difference-in-Differences and pushed `main` (normal push, no force).
- All phases complete.

### 2026-11-25 — Kernelspec rename (user request)
- Removed user-level kernelspec `python3` (~/Library/Jupyter/kernels/python3, which pointed to this `.venv`); registered `agmarknet-did` ("Python 3.12 (agmarknet-did)") instead.
- Notebook metadata, `scripts/build_notebooks.py`, README and IMPLEMENTATION_REPORT updated; notebook 03 re-executed with the new kernel.
