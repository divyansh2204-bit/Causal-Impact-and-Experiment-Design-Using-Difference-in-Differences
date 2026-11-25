# Implementation Report

## 1. What was built

| Requirement | Where |
|---|---|
| Reproducible data pipeline (ingestion, dates, market aliases, commodity filtering, missing values, duplicates, outliers, units, treatment, Post, panel, coverage) | `src/did_analysis/{cleaning,panel,profiling}.py`, `scripts/run_pipeline.py`, `configs/` |
| Cleaned panel datasets | `data/processed/weekly_panel.csv.gz`, `daily_prices.csv.gz`, `event_panel_*.csv.gz` |
| Candidate screening and pre-registration | `docs/RESEARCH_DESIGN.md` (committed as "Pre-register research design") |
| EDA | `scripts/run_eda.py` → `results/figures/eda_01…08*.png`, `results/tables/descriptive_*` |
| Basic 2×2 DiD, TWFE, market×week FE | `src/did_analysis/estimators.py` → `results/tables/primary_regressions.*` |
| Clustered SEs (one- and two-way), wild cluster restricted bootstrap, placebo-commodity RI, placebo dates, placebo year | `src/did_analysis/inference.py`, `analysis.py` → `primary_inference_comparison.*`, `primary_placebo_*`, `placebo_year_*` |
| Event studies (binned and weekly), pre-trend tests (clustered and RI) | `src/did_analysis/event_study.py` → `primary_event_study*`, `res_03/04/05/06*.png` |
| Differential exposure (triple difference) | `analysis.differential_exposure` → `summary.json`, `exposure_placebo_commodities.*` |
| Robustness battery (R1–R11) | `scripts/run_analysis.py` → `robustness_summary.*`, `robustness_leave_one_commodity_out.*`, `res_07*.png` |
| Simulated dataset with known effect, Monte Carlo of inference methods | `src/did_analysis/simulate.py`, `scripts/run_simulation.py` → `data/simulated/`, `results/simulation/`, `res_08*.png` |
| Automated tests | `tests/` (39 tests, all passing) |
| Notebooks (executed) | `notebooks/01…04*.ipynb` (thin wrappers; notebook 03 re-estimates live) |
| Documentation | `docs/*.md`, `README.md`, `PROGRESS.md` |

## 2. Pre-registration audit

The design document was required to be committed before any outcome regression. The `git log`
order is:

| Commit | Time (IST) | Content |
|---|---|---|
| `bff698b` | 2026-11-25 15:55 | Scaffold |
| `8efcc80` | 2026-11-25 16:04 | Profiling, cleaning pipeline, alias mapping, panels. No regressions. |
| **`8871767`** | **2026-11-25 16:07** | **"Pre-register research design"** |
| `956f54b` | 2026-11-25 16:14 | Estimator, inference and simulation code with tests. Run only on **simulated** data. |
| `b2c73a2` | 2026-11-25 16:23 | Monte Carlo on simulated data |
| `fe9b7a4` | 2026-11-25 16:24 | EDA figures (descriptive; no regressions) |
| `272f982` | 2026-11-25 16:28 | First real-data outcome regressions (`scripts/run_analysis.py`, first run shortly before this commit) |

**Finding:** no treatment-effect estimate on real data was produced before the
pre-registration commit. Before it, the following had been done:

- structural profiling;
- pooled per-commodity price summaries, used to detect units and set outlier rules;
- construction of the event panels with the coverage rule, which uses data availability only.

All of this is disclosed at the top of `RESEARCH_DESIGN.md`. The first look at
treated-versus-comparison outcome trends (the EDA figures) came after registration.

**No deviation from the registration order occurred.** The session was interrupted once by a
usage limit, after the Monte Carlo had finished and before the EDA was committed. On resumption
the outputs were checked: the Monte Carlo draws file was complete with 400 replications, and
`plotting.py` was then exercised and committed with the EDA. Nothing was half-written.
Post-registration additions are listed with dates in §12 of `RESEARCH_DESIGN.md`. None changes
the main specification.

## 3. Key data findings (from `results/profiling/`)

| Issue | Finding | Handling |
|---|---|---|
| Bengaluru coverage | The file named 2025–2026 starts on **2026-04-01**, not 2025-01-01 | Excluded from every design (no pre-period) |
| April 2024 gap | Nashik 835 rows, 38.5% of other-month mean (onion code 23: 100 rows, 24%; the spec's 133 includes 33 onion-green rows). Pune 72%, Kolar 88%. Near-zero Nashik reporting on 14, 16–18, 20–21 Apr | Documented; it disqualifies the May 2024 event (its last pre-weeks); outside the primary and secondary windows |
| Market renaming | Old names until about 4 Nov 2025; `X APMC` 1 Nov 2025–2 Sep 2026; `APMC X ` and trailing-space names from 1 Aug 2026; doubled August 2026 row counts | 171 raw names → 69 canonical markets in `configs/market_aliases.csv`; 99 certain, 9 evidence-based, 8 uncertain kept unmerged |
| Commodity spellings | 172 spellings for 152 codes (up to 2 per code) | Keyed on `Commodity_Code` |
| Grades | 8 labels; the pre-2025 data are almost all FAQ, switching to "Local" in Jan–Feb 2025 | Ignored in aggregation (median across reports); market×week FE absorb the relabel |
| Units | No unit column; leafy greens per bundle (median "Rs 5"), livestock per head | Only `rs_per_quintal` commodities used (30,377 rows excluded) |
| Invalid prices | 8 non-positive, 1 min > max, 16 modal outside range, 19 below Rs 100/quintal, 4,840 outliers (> 5× from the commodity-district-month median; mostly leafy greens) including onion at Rs 917,588,483 | Flagged and excluded; R4c keeps the outliers |
| Duplicates | 4,453 exact duplicates; 679 conflicting key pairs | Exact duplicates dropped; conflicting pairs replaced by the median and flagged; R8 drops them |

## 4. Headline results (see `docs/RESULTS_INTERPRETATION.md`)

- **Primary (1 Apr 2025):** −0.852 log points (−57.3%) relative to 22 vegetables. RI
  p = 0.043, the minimum attainable; RI 95% set [−71.8%, −35.6%]. Pre-trend RI p = 0.78.
  Placebo year 2026: +0.358 (RI p = 0.29).
- **The sign is opposite to the expected effect of duty removal.** The relative fall
  coincides with Bangladesh's import stop and rabi arrivals, so it is reported as an
  association with the policy period that does **not** identify the duty's own effect.
- **Differential exposure (Nashik):** −0.228, RI p = 0.12, wild bootstrap by market p = 0.12.
- **Secondary (13 Sep 2024):** +0.429, RI p = 0.12, pre-trend RI p = 0.08. No reliable evidence.
- **Monte Carlo:** conventional clustered SEs reject true nulls 37–73% of the time; RI holds
  4%.

## 5. Verification performed

- `pytest`: 39 tests pass. They cover cleaning, panel construction, treatment and time
  indicators, input validation, missing-value refusal, equivalence with statsmodels and
  linearmodels, known-effect recovery, RI size, power and coverage, and wild bootstrap
  behaviour.
- Notebook 03 re-estimates the main specification live and matches `results/` exactly
  (−0.8518, RI p = 0.0435). Notebook 04 recovers a simulated τ = 0.10 (mean estimate 0.106
  over 30 draws).
- All figures were rendered and inspected for label collisions; three were corrected
  (event-label overlap, title overlap, event-study placebo band drawn as bars).

## 6. Limitations of the implementation

- Agmarknet has no arrivals (quantity) column in these files, so supply and demand channels
  cannot be separated.
- Fixed-effect degrees of freedom are approximated (sum of levels minus redundancies), which
  affects clustered SEs by a few percent, not point estimates or RI.
- The wild bootstrap is exact but brute-force: it re-residualises every draw. This is fine at
  this data size.
- The Monte Carlo is stylised. Its commodity shocks are smaller than the real vegetables',
  so real-data power is lower than the simulated 71% against τ = 0.10.
- One side effect outside the repository: `ipykernel install --user` registers a Jupyter
  kernelspec named `agmarknet-did` (`~/Library/Jupyter/kernels/agmarknet-did`) pointing to this
  project's `.venv`, so that notebooks execute with the project's packages. The notebooks'
  metadata name this kernel. (An earlier registration under the generic name `python3` was
  removed on 2026-11-25.)

## 7. Reproduction

See `README.md` § Reproduce. The full pipeline (pipeline → EDA → analysis → notebooks) runs
in under two minutes on an Apple-silicon laptop. The Monte Carlo (400 replications × 2 wild
bootstraps of 199 draws) takes a few minutes.
