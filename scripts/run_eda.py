"""Phase 4: exploratory figures and descriptive statistics (no regressions).

Usage:  .venv/bin/python scripts/run_eda.py
Requires scripts/run_pipeline.py to have run. Writes results/figures/eda_*.png and
results/tables/descriptive_*.csv.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from did_analysis import plotting as P  # noqa: E402
from did_analysis.config import get_event, load_config, resolve  # noqa: E402


def load_event_panel(processed: Path, name: str) -> pd.DataFrame:
    return pd.read_csv(processed / f"event_panel_{name}.csv.gz", parse_dates=["week"])


def descriptive_table(ep: pd.DataFrame) -> pd.DataFrame:
    p = ep[ep.period.isin(["pre", "post"])]
    g = p.groupby(["treated", "commodity", "period"])["price"]
    t = g.agg(unit_weeks="size", mean="mean", sd="std", p10=lambda s: s.quantile(0.1),
              median="median", p90=lambda s: s.quantile(0.9)).round(1).reset_index()
    return t.sort_values(["treated", "commodity", "period"], ascending=[False, True, False])


def group_table(ep: pd.DataFrame) -> pd.DataFrame:
    p = ep[ep.period.isin(["pre", "post"])]
    rows = []
    for (tr, per), g in p.groupby(["treated", "period"]):
        rows.append({"group": "Onion (treated)" if tr else "Comparison vegetables", "period": per,
                     "units": g.unit_id.nunique(), "markets": g.market_id.nunique(), "unit_weeks": len(g),
                     "mean_log_price": round(g.log_price.mean(), 4), "sd_log_price": round(g.log_price.std(), 4),
                     "median_price_rs_qtl": round(g.price.median(), 0),
                     "mean_days_per_week": round(g.n_days.mean(), 2)})
    return pd.DataFrame(rows)


def main() -> None:
    cfg = load_config()
    P.setup()
    processed = resolve(cfg, "processed_dir")
    fig, tab, prof = (resolve(cfg, "results_dir") / s for s in ("figures", "tables", "profiling"))
    weekly = pd.read_csv(processed / "weekly_panel.csv.gz", parse_dates=["week"])
    monthly = pd.read_csv(prof / "monthly_rows_by_district.csv")
    daily_rows = pd.read_csv(prof / "daily_rows_mar_may_2024.csv")

    P.coverage_monthly(monthly, fig / "eda_01_coverage_monthly.png")
    P.april_gap_daily(daily_rows, fig / "eda_02_april_2024_gap.png")
    P.onion_price_trends(weekly, fig / "eda_03_onion_price_trends.png")
    P.seasonality(weekly, fig / "eda_04_seasonality.png", {23: "Onion", 24: "Potato", 78: "Tomato"})

    for key in ("primary", "secondary"):
        ev = get_event(cfg, key)
        ep = load_event_panel(processed, ev.name)
        tag = "primary" if key == "primary" else "secondary"
        P.treated_vs_control(
            ep, str(ev.event_week.date()), [str(w.date()) for w in ev.anticipation_weeks],
            fig / f"eda_05_treated_vs_control_{tag}.png",
            f"Onion vs comparison vegetables, same markets: {ev.description.split('(')[0].strip()}")
        descriptive_table(ep).to_csv(tab / f"descriptive_by_commodity_{ev.name}.csv", index=False)
        group_table(ep).to_csv(tab / f"descriptive_groups_{ev.name}.csv", index=False)
        if key == "primary":
            P.price_distributions(ep, fig / "eda_06_price_distributions_primary.png")
            P.missing_heatmap(ep, fig / "eda_07_missing_pattern_primary.png")
            P.market_variation(ep, fig / "eda_08_market_variation_onion_primary.png")
            # pre-trend and post-trend (descriptive): mean centred log price by period, by district
            pre_mean = ep[ep.period == "pre"].groupby("unit_id")["log_price"].mean()
            e2 = ep.assign(y_dm=ep.log_price - ep.unit_id.map(pre_mean))
            trend = e2.groupby(["district", "treated", "week"])["y_dm"].mean().reset_index()
            trend.to_csv(tab / "descriptive_centred_trends_by_district_primary.csv", index=False)

    # missing-value summary of the full weekly panel (share of weeks observed, by district & group)
    print("EDA figures written to", fig)


if __name__ == "__main__":
    main()
