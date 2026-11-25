"""Create and execute the project notebooks (thin wrappers around src/did_analysis).

Usage:  .venv/bin/python scripts/build_notebooks.py
"""
from pathlib import Path

import nbformat as nbf
from nbconvert.preprocessors import ExecutePreprocessor

ROOT = Path(__file__).resolve().parents[1]
# Register once with:  .venv/bin/python -m ipykernel install --user --name agmarknet-did --display-name "Python 3.12 (agmarknet-did)"
KERNEL = {"name": "agmarknet-did", "display_name": "Python 3.12 (agmarknet-did)", "language": "python"}
NB = ROOT / "notebooks"
SETUP = """import sys, json
from pathlib import Path
ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(ROOT / "src"))
import pandas as pd, numpy as np
from IPython.display import Image, display, Markdown
pd.set_option("display.width", 200); pd.set_option("display.max_columns", 30)
RES = ROOT / "results"; TAB = RES / "tables"; FIG = RES / "figures"; PROF = RES / "profiling"
"""


def md(s):
    return nbf.v4.new_markdown_cell(s)


def code(s):
    return nbf.v4.new_code_cell(s)


notebooks = {
    "01_data_pipeline_and_profiling.ipynb": [
        md("# 01 · Data pipeline and profiling\n\nRuns on the outputs of `scripts/run_pipeline.py`. All logic lives in `src/did_analysis/` (cleaning, panel, profiling); this notebook only displays results.\n\n**Unit of observation:** commodity × canonical market × week (Monday start). **Outcome:** log of the weekly median of daily modal prices (Rs/quintal)."),
        code(SETUP),
        md("## Raw files\nNote Bengaluru: the file named 2025–2026 actually starts on 2026-04-01, so it has no pre-period for any candidate event and is excluded."),
        code('pd.read_csv(PROF / "raw_file_summary.csv")'),
        md("## Cleaning audit (row counts at each step; nothing imputed)"),
        code('pd.read_csv(PROF / "cleaning_audit.csv")'),
        md("## April 2024 coverage gap (all districts)"),
        code('display(pd.read_csv(PROF / "april_2024_gap.csv"))\ndisplay(Image(FIG / "eda_02_april_2024_gap.png"))'),
        md("## Market-alias mapping\nExplicit table `configs/market_aliases.csv`. Merges are backed by evidence: identical modal prices on overlapping (commodity, variety, grade, date) keys. Uncertain names are kept unmerged."),
        code('al = pd.read_csv(ROOT / "configs/market_aliases.csv", keep_default_na=False)\ndisplay(al.merge_status.value_counts())\ndisplay(al[al.merge_status.isin(["merged_evidence", "uncertain_not_merged"])][["district","raw_market","canonical_market","merge_status","evidence"]])\npd.read_csv(PROF / "alias_overlap_checks.csv").sort_values("identical_share").head(15)'),
        md("## Commodity spellings, price flags, duplicates"),
        code('display(pd.read_csv(PROF / "commodity_spellings.csv").head(10))\ndisplay(pd.read_csv(PROF / "price_flag_summary.csv"))'),
        md("## Grade labels change from FAQ to Local (Jan–Feb 2025)"),
        code('g = pd.read_csv(PROF / "grade_labels_by_month.csv"); g[g.month.between("2024-10", "2025-04")]'),
        md("## Coverage of the primary estimation sample"),
        code('display(pd.read_csv(TAB / "sample_composition_duty_withdrawal_2025.csv"))\ndisplay(Image(FIG / "eda_01_coverage_monthly.png"))'),
    ],
    "02_exploratory_analysis.ipynb": [
        md("# 02 · Exploratory analysis\n\nFigures are produced by `scripts/run_eda.py` (functions in `src/did_analysis/plotting.py`). Descriptive only: no regressions here."),
        code(SETUP),
        *[x for f, t in [
            ("eda_03_onion_price_trends.png", "Onion price trends and policy dates"),
            ("eda_05_treated_vs_control_primary.png", "Treated vs comparison, primary window (pre and post trends)"),
            ("eda_05_treated_vs_control_secondary.png", "Treated vs comparison, secondary window"),
            ("eda_04_seasonality.png", "Seasonality by calendar month and year"),
            ("eda_06_price_distributions_primary.png", "Price distributions"),
            ("eda_07_missing_pattern_primary.png", "Missing-data pattern"),
            ("eda_08_market_variation_onion_primary.png", "Market-level variation"),
        ] for x in (md(f"## {t}"), code(f'Image(FIG / "{f}")'))],
        md("## Descriptive statistics"),
        code('display(pd.read_csv(TAB / "descriptive_groups_duty_withdrawal_2025.csv"))\npd.read_csv(TAB / "descriptive_by_commodity_duty_withdrawal_2025.csv").head(12)'),
    ],
    "03_did_estimation_and_inference.ipynb": [
        md("# 03 · Difference-in-differences estimation and inference (primary design)\n\nThis notebook **re-estimates live** from the processed event panel with the package functions, so its numbers can be checked against `results/`. Design: pre-registered in `docs/RESEARCH_DESIGN.md`."),
        code(SETUP + "from did_analysis import analysis as A\nfrom did_analysis.estimators import did_2x2, estimate_did\nfrom did_analysis.inference import placebo_commodity_ri\nep = pd.read_csv(ROOT / 'data/processed/event_panel_duty_withdrawal_2025.csv.gz', parse_dates=['week'])\ns = A.main_sample(ep)\nA.identifying_units(s)"),
        md("## (1) Basic 2×2 model\n$Y_{it} = \\alpha + \\beta_1 Treat_i + \\beta_2 Post_t + \\beta_3 (Treat_i \\times Post_t) + \\varepsilon_{it}$\n\n$\\beta_3$ = (onion post − onion pre) − (comparison post − comparison pre): the difference of changes."),
        code('print(did_2x2(s, cluster="unit_id").summary().tables[1])'),
        md("## (2) TWFE and (3) main specification with market×week FE"),
        code('for spec in ["twfe_unit_week", "unit_marketweek"]:\n    r = estimate_did(s, spec, cluster="unit_id")\n    print(spec, round(r.params["treat_post"], 4), "SE(unit)", round(r.bse["treat_post"], 4), "->", round(A.pct(r.params["treat_post"]), 1), "%")'),
        md("## Inference: one treated commodity\nClustered SEs are shown, but the Monte Carlo (`04`) shows they over-reject badly here. Primary: placebo-commodity randomisation inference."),
        code('ri = placebo_commodity_ri(s, A.MAIN_FE)\nprint({k: ri[k] for k in ["estimate", "p_value_coef", "p_value_t", "p_value_standardised", "min_attainable_p", "ci"]})\ndisplay(pd.read_csv(TAB / "primary_inference_comparison.csv"))\nImage(FIG / "res_01_placebo_commodities_primary.png")'),
        md("## Event study and pre-trends"),
        code('display(pd.read_csv(TAB / "primary_event_study.csv"))\nprint(json.load(open(RES / "summary.json"))["primary_pretrend"])\nImage(FIG / "res_03_event_study_primary.png")'),
        md("## Seasonality check: placebo year 2026"),
        code('print(json.load(open(RES / "summary.json"))["placebo_year"])\nImage(FIG / "res_05_event_study_2025_vs_placebo_2026.png")'),
        md("## Differential exposure (Nashik) and the secondary event"),
        code('S = json.load(open(RES / "summary.json"))\nprint(S["differential_exposure"])\nprint(S["secondary"]["main"], S["secondary"]["ri"]["p_value_coef"], S["secondary"]["pretrend"]["p_ri"])\nImage(FIG / "res_06_event_study_secondary.png")'),
    ],
    "04_robustness_and_simulation.ipynb": [
        md("# 04 · Robustness and simulation\n\nRobustness outputs from `scripts/run_analysis.py`; Monte Carlo from `scripts/run_simulation.py`. **Simulated results are for validating methods only and are never real policy effects.**"),
        code(SETUP),
        code('rob = pd.read_csv(TAB / "robustness_summary.csv")\ndisplay(rob[["group","label","estimate","se_unit","lower","upper","p_ri","pct"]].round(3))\nImage(FIG / "res_07_robustness_forest_primary.png")'),
        code('display(pd.read_csv(TAB / "primary_placebo_dates.csv").round(3))\nImage(FIG / "res_02_placebo_dates_primary.png")'),
        md("## Known-effect recovery on simulated data (live)"),
        code("from did_analysis.simulate import simulate_panel\nfrom did_analysis.estimators import estimate_did\nest = [estimate_did(simulate_panel(tau=0.10, seed=k), 'unit_marketweek').params['treat_post'] for k in range(30)]\nprint('SIMULATED: true tau = 0.10; mean estimate =', round(float(np.mean(est)), 4), '; sd =', round(float(np.std(est)), 4))"),
        md("## Monte Carlo size and power (SIMULATED)"),
        code('display(pd.read_csv(RES / "simulation/monte_carlo_inference.csv"))\nImage(FIG / "res_08_monte_carlo_size_power.png")'),
    ],
}

ep = ExecutePreprocessor(timeout=600, kernel_name=KERNEL["name"])
for name, cells in notebooks.items():
    nb = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": KERNEL})
    ep.preprocess(nb, {"metadata": {"path": str(NB)}})
    nbf.write(nb, NB / name)
    print("executed", name)
