# Causal Impact and Experiment Design Using Difference-in-Differences

**Did India's onion export-policy changes move wholesale onion prices?** This project is a
pre-registered difference-in-differences evaluation on Agmarknet daily mandi prices for
Nashik, Pune and Kolar, 2024–2026.

## Live dashboard

**[Open the interactive dashboard](https://causal-impact-and-experiment-design-using-did.streamlit.app/)** (Streamlit Community Cloud, free tier; it may take up to a minute to wake if idle).

The dashboard recomputes the main difference-in-differences estimate, placebo-commodity randomisation inference, event studies, placebo dates and the placebo year live from the committed processed panels, using the project's own code. The wild cluster bootstrap, Monte Carlo simulation and robustness checks are shown from saved results. A sensitivity explorer lets visitors vary the comparison group, districts and post-period; those variations are exploratory and not part of the pre-registered analysis. Details: `dashboard/README.md` on the `streamlit-cloud-demo` branch.

## Result in one paragraph

After the 20% onion export duty was withdrawn on 1 April 2025, onion wholesale prices fell
**about 57% relative to 22 comparison vegetables in the same markets and weeks**: −0.852 log
points.

- Randomisation-inference p = 0.043, the minimum attainable. The 95% randomisation-inference confidence set runs from −72% to
  −36%.
- The pre-trend test using randomisation inference (RI) did not detect a difference (p = 0.78). This does not establish parallel trends. The pattern was not repeated in the 2026 placebo year.

Removing an export duty should *raise* domestic prices, and the fall coincides with
Bangladesh stopping imports of Indian onion (2 Mar–about 17 Aug 2025) and with heavy rabi
arrivals. The estimate is therefore **an association with the policy period, not the effect of
the duty**, and the duty's own effect is not identified. The secondary event (13 Sep 2024 duty
cut) shows no reliable evidence: RI p = 0.12, and its pre-trends fail.

Full write-up: [docs/RESULTS_INTERPRETATION.md](docs/RESULTS_INTERPRETATION.md).

![Event study](results/figures/res_03_event_study_primary.png)

## What the project demonstrates

- **Intervention screening:** three candidate onion policies (and others) scored on eight
  criteria, then pre-registered before any regression ([docs/RESEARCH_DESIGN.md](docs/RESEARCH_DESIGN.md)).
- **Data engineering on messy public data:**
  - an explicit, evidence-backed alias table for 171 market names;
  - commodity codes as keys;
  - unit safety;
  - validity and outlier flags;
  - exact and conflicting duplicates;
  - coverage reports. The April 2024 gap is documented, and Bengaluru turns out to start only
    in April 2026.
- **Designs:** basic 2×2 difference-in-differences (DiD), two-way fixed effects (TWFE), and the main specification with unit and market-by-week fixed effects;
  binned and weekly event studies; a differential-exposure triple difference; a secondary
  event.
- **Inference that matches the assignment mechanism.** With one treated commodity, clustered
  standard errors over-reject 37–73% of the time in simulation. The project uses placebo-commodity
  randomisation inference with confidence sets by test inversion, placebo dates, a placebo
  year, and the wild cluster restricted bootstrap with its limits shown.
- **Robustness:** alternative control groups, windows, outcome transformations, exclusions,
  anticipation timing, cleaning rules, daily frequency, detrending and fixed-effect structure.
- **Validation:** 39 pytest tests, including recovery of known simulated effects, and a Monte
  Carlo of size and power for every inference method.

## Repository layout

```
configs/      config.yaml (all design parameters), market_aliases.csv, commodities.csv
data/raw/     Agmarknet CSVs (NOT committed; place the 7 files here)
data/interim/ cleaned record-level parquet (regenerated, not committed)
data/processed/ daily and weekly panels, event panels (committed, small)
data/simulated/ labelled synthetic panel with known effect
src/did_analysis/ cleaning, panel, profiling, estimators, inference, event_study, analysis, simulate, plotting
scripts/      run_pipeline.py, run_eda.py, run_analysis.py, run_simulation.py, build_notebooks.py
notebooks/    01 pipeline & profiling · 02 EDA · 03 estimation & inference · 04 robustness & simulation
tests/        pytest suite
results/      profiling/, tables/ (.csv + .md), figures/, simulation/, summary.json
docs/         RESEARCH_DESIGN, ARCHITECTURE, PROJECT_EXPLANATION, STATISTICAL_ASSUMPTIONS,
              RESULTS_INTERPRETATION, IMPLEMENTATION_REPORT
```

## Reproduce

Requirements: macOS or Linux with **Python 3.12**. Raw data are the Agmarknet "Variety-wise
Daily Market Prices" downloads from data.gov.in, saved as:

- `data/raw/nashik_2024.csv`, `nashik_2025_2026.csv`
- `pune_2024.csv`, `pune_2025_2026.csv`
- `kolar_2024.csv`, `kolar_2025_2026.csv`
- `bengaluru_2025_2026.csv`

```bash
git clone https://github.com/divyansh2204-bit/Causal-Impact-and-Experiment-Design-Using-Difference-in-Differences.git
cd Causal-Impact-and-Experiment-Design-Using-Difference-in-Differences
# 1. environment

python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt          # exact versions: requirements-lock.txt

# 2. tests (simulation tests run without raw data)

.venv/bin/python -m pytest -q

# 3. data pipeline: profiling, cleaning, panels (about 10 s)

.venv/bin/python scripts/run_pipeline.py

# 4. exploratory figures and descriptive tables

.venv/bin/python scripts/run_eda.py

# 5. Monte Carlo on SIMULATED data (a few minutes; optional, feeds res_08 figure)

.venv/bin/python scripts/run_simulation.py --reps 200

# 6. pre-registered estimation, inference, event studies, robustness (about 10 s)

.venv/bin/python scripts/run_analysis.py --B 999

# 7. rebuild and execute the notebooks

.venv/bin/python -m ipykernel install --user --name agmarknet-did --display-name "Python 3.12 (agmarknet-did)"   # once: kernel for this venv
.venv/bin/python scripts/build_notebooks.py
```

All results are deterministic given the seeds in `configs/config.yaml` and the scripts.

## Key files

| Question | File |
|---|---|
| Why this event, design and inference? | [docs/RESEARCH_DESIGN.md](docs/RESEARCH_DESIGN.md) |
| Headline estimates | [results/summary.json](results/summary.json), [results/tables/primary_regressions.md](results/tables/primary_regressions.md) |
| Inference comparison | [results/tables/primary_inference_comparison.md](results/tables/primary_inference_comparison.md) |
| Event study | [results/tables/primary_event_study.md](results/tables/primary_event_study.md), [results/figures/res_03_event_study_primary.png](results/figures/res_03_event_study_primary.png) |
| Placebo year | [results/figures/res_05_event_study_2025_vs_placebo_2026.png](results/figures/res_05_event_study_2025_vs_placebo_2026.png) |
| Robustness | [results/tables/robustness_summary.md](results/tables/robustness_summary.md), [results/figures/res_07_robustness_forest_primary.png](results/figures/res_07_robustness_forest_primary.png) |
| Data quality | `results/profiling/*.csv`, [configs/market_aliases.csv](configs/market_aliases.csv) |
| Monte Carlo (simulated) | [results/simulation/monte_carlo_inference.csv](results/simulation/monte_carlo_inference.csv), [results/figures/res_08_monte_carlo_size_power.png](results/figures/res_08_monte_carlo_size_power.png) |

## Data source and caveats

Agmarknet (Directorate of Marketing & Inspection) via data.gov.in, variety-wise daily market
prices. Prices are modal wholesale prices in Rs/quintal; commodities quoted in other units are
excluded. The raw files are not redistributed here. Simulated data in `data/simulated/` and
`results/simulation/` are synthetic, are labelled as such, and are never real policy effects.
