# CLAUDE CODE TASK: BUILD A COMPLETE CAUSAL IMPACT AND EXPERIMENT DESIGN PROJECT

You are an autonomous senior data scientist, econometrician, and Python engineer.

Build a complete, statistically defensible, reproducible causal inference project from scratch.

**Project name:** Causal Impact and Experiment Design Using Difference-in-Differences

**Repository folder:** `Causal-Impact-and-Experiment-Design-Using-Difference-in-Differences`

Work inside the current VS Code workspace. Build the entire project autonomously, including data preparation, statistical analysis, visualisations, robustness checks, tests, and documentation.

Do not stop after planning or creating notebooks.

## 1. Project objective

Estimate the causal impact of a real market-related intervention on agricultural commodity prices in India using Difference-in-Differences (DiD).

The project must distinguish causal inference from correlation and prediction.

It should demonstrate:

- Policy evaluation
- Treatment and control group construction
- Panel data preparation
- Difference-in-Differences regression
- Parallel trends analysis
- Fixed effects
- Clustered standard errors
- Event-study analysis where appropriate
- Robustness and sensitivity testing

## 2. Technology stack

Use:

- Python
- Pandas
- NumPy
- Statsmodels
- linearmodels, where appropriate
- Matplotlib
- Seaborn or Plotly
- SciPy
- Jupyter
- Pytest

Use free and open-source packages.

## 3. Dataset and intervention selection

Start with Agmarknet agricultural commodity price data.

Find a real, documented market policy or intervention that can reasonably support a causal analysis.

Potential areas to investigate include agricultural marketing reforms, market infrastructure interventions, or phased market-system adoption.

Do not assume that any particular intervention has a credible causal design.

Before estimating effects, define selection criteria covering:

1. Documented intervention timing.
2. Identifiable treatment group.
3. Credible comparison group.
4. Sufficient pre-intervention observations.
5. Sufficient post-intervention observations.
6. Availability of consistent outcome data.
7. Risk of spillovers.
8. Risk of concurrent confounding policies.

Document all candidate interventions considered and explain the final selection.

Do not choose an intervention because it produces statistically significant results.

If no credible real intervention can be established, build a complete demonstration using clearly labelled simulated panel data, implement all statistical methods, and report that real-world causal identification remains unverified.

Never present simulated results as real policy effects.

## 4. Data pipeline

Implement:

- Data ingestion
- Date parsing
- Market identifier standardisation
- Commodity filtering
- Missing-value analysis
- Duplicate detection
- Outlier investigation
- Treatment assignment
- Pre/post intervention indicators
- Panel construction
- Data coverage reporting

Create a reproducible cleaned panel dataset.

Document the unit of observation and outcome variable.

## 5. Exploratory analysis

Generate:

- Commodity price trends
- Treated versus control group comparisons
- Pre-intervention trends
- Post-intervention trends
- Price distributions
- Missing-data patterns
- Market-level variation
- Seasonality analysis

Use clear charts with labelled axes, units, dates, and data sources.

## 6. Baseline Difference-in-Differences

Implement the basic model:

Y_it = α + β1 Treatment_i + β2 Post_t + β3(Treatment_i × Post_t) + ε_it

Explain the treatment interaction coefficient.

Also implement a suitable panel fixed-effects specification:

Y_it = α_i + λ_t + β(Treatment_i × Post_t) + ε_it

Use appropriate market and time fixed effects.

## 7. Statistical inference

Implement standard errors appropriate to the data and treatment assignment.

Consider:

- Within-market serial correlation
- Treatment assignment level
- Clustered standard errors
- Number of independent treatment clusters
- Common time shocks

Do not use conventional independent-observation standard errors without justification.

## 8. Identification analysis

Evaluate:

- Parallel trends
- Treatment and control comparability
- Spillovers
- Confounding shocks
- Seasonality
- Anticipation effects
- Intervention timing

Create event-study estimates where supported by the design.

If treatment adoption is staggered, investigate modern staggered-adoption estimators rather than automatically relying on conventional two-way fixed effects.

## 9. Robustness checks

Implement appropriate tests such as:

- Alternative control groups
- Alternative time windows
- Placebo intervention dates
- Alternative outcome transformations
- Excluding potentially contaminated markets
- Sensitivity to clustering
- Pre-trend diagnostics

Only use robustness tests that are meaningful for the selected design.

## 10. Results

Generate:

- Descriptive statistics
- Regression tables
- Treatment-effect estimates
- Confidence intervals
- Event-study plots where applicable
- Robustness comparison tables
- Interpretation of effect sizes
- Limitations

Save actual outputs in the `results/` directory.

Do not fabricate coefficients or significance levels.

## 11. Testing

Create automated tests for:

- Panel construction
- Treatment assignment
- Time indicators
- Regression input validation
- Missing-value handling
- Estimator behaviour on synthetic data
- Expected recovery of known simulated effects

Include a simulated dataset with a known treatment effect to verify that the implementation behaves as expected.

## 12. Repository structure

Create:

- `src/`
- `data/`
- `notebooks/`
- `configs/`
- `tests/`
- `results/`
- `docs/`
- `README.md`
- Dependency files
- `.gitignore`

Keep reusable statistical functions separate from notebooks.

## 13. Documentation

Create:

- `docs/RESEARCH_DESIGN.md`
- `docs/ARCHITECTURE.md`
- `docs/PROJECT_EXPLANATION.md`
- `docs/STATISTICAL_ASSUMPTIONS.md`
- `docs/RESULTS_INTERPRETATION.md`
- `docs/INTERVIEW_PREPARATION.md`
- `docs/IMPLEMENTATION_REPORT.md`

Explain causal inference from first principles.

Include at least 25 interview questions covering DiD, parallel trends, fixed effects, confounding, clustering, spillovers, and robustness.

## 14. Completion criteria

The project must contain a reproducible dataset pipeline, functioning DiD estimation, statistically appropriate inference, visualisations, robustness analysis, and automated tests.

If a credible real-world causal design cannot be established, finish the complete technical implementation using simulated data and document the limitation.

Provide exact commands to reproduce the analysis.

Begin implementation immediately and continue autonomously until all feasible components are completed.

## 15. Environment, data and design specifics (added by project owner)

This section overrides any conflicting instruction in sections 1–14.

### Environment
- macOS (Apple Silicon, 16 GB RAM). Create the virtual environment in `.venv`
  with Python 3.12 (`python3.12 -m venv .venv`), NOT the system default Python 3.15.
- Do NOT use, create, or modify anything in PostgreSQL. No LLM is needed; do not use Ollama.
- The workspace already contains `docs/spec.md` and `data/raw/`. Do not delete or
  modify these. Build the project around them.

### Data (already downloaded manually from data.gov.in — do NOT download anything)
- Agmarknet "Variety-wise Daily Market Prices", all commodities, in `data/raw/`:
  - `nashik_2024.csv` (Maharashtra, 24,712 rows), `nashik_2025_2026.csv` (33,685)
  - `pune_2024.csv` (Maharashtra, 65,558 rows), `pune_2025_2026.csv` (84,889)
  - `kolar_2024.csv` (Karnataka, 25,540 rows), `kolar_2025_2026.csv` (20,699)
  - `bengaluru_2025_2026.csv` (Karnataka, 9,220 rows)
- `*_2024.csv` cover 01/01/2024–31/12/2024; `*_2025_2026.csv` cover
  01/01/2025–31/10/2026. Bengaluru has NO 2024 data (the portal returned none):
  exclude its markets from any comparison that needs a pre-period, and document this.
- Columns: Arrival_Date (DD/MM/YYYY), Commodity, Commodity_Code, District, Grade,
  Market, Max_Price, Min_Price, Modal_Price, State, Variety.
- Known issues (from earlier projects on the 2025–26 files; re-profile ALL files):
  market renaming around Nov 2025 (e.g. `Nasik` → `Nasik APMC` → `APMC Nasik `),
  which also creates duplicate reports under old and new names; 2–3 spellings per
  Commodity_Code; ~8 Grade values; exact and conflicting duplicates; some zero or
  invalid prices; no price-unit column (most Rs/quintal; some per head or other
  units — never mix units). Use an explicit, reviewable market-alias mapping;
  flag uncertain merges instead of merging them.
- Coverage gap to investigate, not ignore: April 2024 is unusually thin in Nashik
  (835 rows vs ~1,800–2,600 in other months; only 133 onion rows). Check all
  districts, report it, and assess how it affects any 2024 event window. Never
  impute silently.

### Candidate interventions (verify each from official or reputable sources;
### cite them in RESEARCH_DESIGN.md)
1. Onion export ban (8 Dec 2023) lifted on 4 May 2024, with a minimum export
   price of USD 550/tonne and a 40% export duty.
2. Onion export duty reduced from 40% to 20% effective 13 Sep 2024.
3. Onion export duty (20%) withdrawn effective 1 Apr 2025 (Ministry of Finance
   Notification No. 19/2025-Customs, dated 22 Mar 2025).
- You may consider other documented interventions, but apply the eight selection
  criteria to every candidate and document the scoring honestly.
- Design challenges you must address explicitly: these are NATIONAL policies, so
  there are no untreated onion markets. Possible designs include onion vs comparison
  commodities in the same markets (check comparison commodities had no concurrent
  policy change, and discuss substitution/spillovers) or differential exposure
  (e.g. export-oriented onion hubs such as Lasalgaon/Nashik vs other markets).
  Known confounders: rabi onion harvest arrivals around March–May (seasonality),
  the 2024 general elections, and the April 2024 data gap.
- Inference: with only ONE treated commodity (or very few treated clusters),
  conventional clustered standard errors can be unreliable. Report them, but also
  use placebo/permutation-based inference (e.g. placebo commodities and placebo
  dates) and/or wild cluster bootstrap where appropriate, and explain why.

### Pre-registration (IMPORTANT)
- Before estimating any treatment effect, write `docs/RESEARCH_DESIGN.md` with the
  chosen intervention, treatment and comparison groups, unit of observation,
  outcome (and transformation), event and estimation windows, main specification,
  inference method, and planned robustness checks. Commit it with the message
  "Pre-register research design" BEFORE running any outcome regression. Any later
  change to the design must be recorded as a dated deviation with its reason.
- Choose the event and design by the selection criteria, never by which gives a
  significant result. If identification is weak, say so plainly; report estimates
  as associations under stated assumptions rather than claiming causal effects.

### Workflow rules
- Initialise git at the start. Commit after each completed phase with a clear
  message. At the end, create a NEW PRIVATE GitHub repo named
  `Causal-Impact-and-Experiment-Design-Using-Difference-in-Differences` with `gh` and push to it.
- NEVER push to, modify, or delete any existing GitHub repository. NEVER use
  `git push --force` or `--force-with-lease`. If the repo name is already taken
  or any push fails, stop, record it in PROGRESS.md, and leave the push to me.
- Never commit `data/raw/`, `.env`, or `.venv/`. Before pushing, run
  `git ls-files | grep -Ei 'data/raw|(^|/)\.env$|\.venv'` and push only if it
  prints nothing.
- Maintain `PROGRESS.md`: after each phase, record what is done and what is next,
  so a new session can resume if this one stops.
- Never describe anything you wrote as "hand-written", "manually verified", or
  "human-reviewed".
- Screenshots are optional. If capturing them needs system permissions, skip them.