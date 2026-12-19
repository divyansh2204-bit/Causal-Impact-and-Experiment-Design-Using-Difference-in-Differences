# Interactive dashboard

A read-only Streamlit dashboard for the onion export-policy difference-in-differences
project. It reruns the published analysis on the committed panels and shows the saved results
that are too slow to rerun, or that need the raw data.

It adds no new analysis. Every number on screen comes from one of two places:

- **Live:** the project's own functions in `src/did_analysis`, run on `data/processed/*.csv.gz`
  with the same arguments as `scripts/run_analysis.py`. Each live table is checked against the
  matching committed table, and the page shows the largest difference.
- **Saved:** a committed results file (`results/summary.json`, `results/tables/*.csv`,
  `results/simulation/*.csv`).

The wording follows `README.md` and `docs/RESULTS_INTERPRETATION.md`. The event dates come
from `configs/config.yaml`. The Bangladesh import-stop period comes from `README.md`.

## Pages

| Page | Live | Saved (source file) |
|---|---|---|
| Overview | Headline estimate, % change, RI p, 95% RI set, sample counts; secondary-event RI p and pre-trend p | — |
| Price explorer | Weekly prices, log prices and indices from `weekly_panel.csv.gz` | — |
| DiD estimate | 2×2 means, three pre-registered specifications, identifying units | — |
| Event study | Binned and weekly event studies, placebo band, pre-trend Wald and RI p, 2025 vs 2026 | 2025 − 2026 difference and its RI p (`summary.json` → `placebo_year`) |
| Inference | Placebo-commodity RI, RI sets, placebo dates, IID/clustered/two-way variants | Wild cluster bootstrap rows (`primary_inference_comparison.csv`); Monte Carlo, **SIMULATED** (`results/simulation/monte_carlo_inference.csv`) |
| Robustness | — | `robustness_summary.csv`, `robustness_leave_one_commodity_out.csv`. R4c and R8 need raw data; R5d and R9 were rebuilt from record-level data |
| Other designs | Secondary event (13 Sep 2024): estimate, RI, pre-trend, event study | Nashik triple difference (`summary.json` → `differential_exposure`, `exposure_placebo_commodities.csv`) |
| Sensitivity explorer | Your own subsets of the committed primary panel: estimate, SE, RI p and set | — (exploration only, not pre-registered) |
| Data and method notes | Text only | — |

With its default settings, the sensitivity explorer reproduces the published main estimate
exactly. Dropping any one vegetable reproduces the matching row of
`robustness_leave_one_commodity_out.csv`.

## Run locally

Use a separate environment. The project's `.venv` is for the full analysis.

```bash
python3.12 -m venv ~/.venvs/did-dashboard
~/.venvs/did-dashboard/bin/pip install -r dashboard/requirements.txt pytest
~/.venvs/did-dashboard/bin/streamlit run dashboard/app.py      # from the repository root
~/.venvs/did-dashboard/bin/python -m pytest -q tests/test_dashboard.py
```

The app needs only committed files. It does not need `data/raw` or `data/interim`, it writes
no files, and it does not import `src/did_analysis/plotting.py`. All charts use Plotly.

## Streamlit Community Cloud settings

| Setting | Value |
|---|---|
| Repository | `divyansh2204-bit/Causal-Impact-and-Experiment-Design-Using-Difference-in-Differences` |
| Branch | `streamlit-cloud-demo` |
| Main file path | `dashboard/app.py` |
| Python version (Advanced settings) | 3.12 |

Community Cloud installs `dashboard/requirements.txt`, because it sits next to the main file.
It does not use the root `requirements.txt`, so Jupyter, linearmodels and matplotlib are not
installed. The theme and the headless setting come from `.streamlit/config.toml`. The published
results take about 2 s to compute the first time a server process needs them. After that they
are cached and shared, which is safe because the app is read-only.

## Data credit

Agmarknet (Directorate of Marketing & Inspection), variety-wise daily market prices, via
data.gov.in. The dashboard uses derived weekly panels committed in the repository; raw files
are not redistributed. Simulated data are synthetic, are labelled as such, and are never real
policy effects.
