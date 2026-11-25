"""Monte Carlo validation on SIMULATED data (no real policy effect is estimated here).

Writes:
  data/simulated/simulated_panel_tau_0.10.csv.gz   one labelled synthetic panel
  results/simulation/monte_carlo_inference.csv     size / power / coverage by method
  results/simulation/monte_carlo_draws.csv         per-replication estimates and p-values

Usage:  .venv/bin/python scripts/run_simulation.py [--reps 200]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from did_analysis.config import load_config, resolve  # noqa: E402
from did_analysis.estimators import estimate_did, fe_ols  # noqa: E402
from did_analysis.inference import placebo_commodity_ri, wild_cluster_bootstrap  # noqa: E402
from did_analysis.simulate import simulate_panel  # noqa: E402

FE = ["unit_id", "market_week"]


def one_rep(tau: float, seed: int, B: int) -> dict:
    df = simulate_panel(tau=tau, seed=seed, n_markets=30, n_controls=22, sd_ct=0.04, rho_ct=0.7)
    out = {"tau": tau, "seed": seed}
    r = estimate_did(df, "unit_marketweek", cluster="unit_id")
    out["estimate"] = float(r.params["treat_post"])
    for label, cl in [("iid", None), ("cluster_unit", "unit_id"), ("cluster_market", "market_id"),
                      ("cluster_commodity", "commodity_code"), ("cluster_unit_week", ["unit_id", "week_id"])]:
        rr = fe_ols(df, "log_price", ["treat_post"], fe=FE, cluster=cl)
        out[f"p_{label}"] = float(rr.pvalues["treat_post"])
    ri = placebo_commodity_ri(df, FE)
    out["p_ri_coef"], out["p_ri_t"], out["p_ri_std"] = ri["p_value_coef"], ri["p_value_t"], ri["p_value_standardised"]
    lo, hi = ri["ci"][0.05]
    out["ri_ci95_covers"] = bool(lo <= tau <= hi)
    for cl in ("commodity_code", "market_id"):
        w = wild_cluster_bootstrap(df, "log_price", "treat_post", FE, cl, B=B, seed=seed)
        out[f"p_wcr_{cl}"] = w["p_value"]
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=200)
    ap.add_argument("--B", type=int, default=199)
    args = ap.parse_args()
    cfg = load_config()
    sim_dir = resolve(cfg, "simulated_dir")
    out_dir = resolve(cfg, "results_dir") / "simulation"
    sim_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    example = simulate_panel(tau=0.10, seed=2025, n_controls=22, anticipation_weeks=2)
    example.insert(0, "data_label", "SIMULATED - not real prices")
    example.to_csv(sim_dir / "simulated_panel_tau_0.10.csv.gz", index=False)

    rows = []
    for tau in (0.0, 0.10):
        for s in range(args.reps):
            rows.append(one_rep(tau, 10_000 + s, args.B))
        print(f"tau={tau}: done {args.reps} reps")
    draws = pd.DataFrame(rows)
    draws.to_csv(out_dir / "monte_carlo_draws.csv", index=False)

    pcols = [c for c in draws.columns if c.startswith("p_")]
    summ = []
    for tau, g in draws.groupby("tau"):
        for c in pcols:
            summ.append({"tau": tau, "method": c[2:], "reject_rate_5pct": (g[c] <= 0.05).mean(),
                         "reject_rate_10pct": (g[c] <= 0.10).mean()})
        summ.append({"tau": tau, "method": "estimate_bias", "reject_rate_5pct": np.nan, "reject_rate_10pct": np.nan,
                     "value": g["estimate"].mean() - tau})
        summ.append({"tau": tau, "method": "estimate_rmse", "reject_rate_5pct": np.nan, "reject_rate_10pct": np.nan,
                     "value": float(np.sqrt(((g["estimate"] - tau) ** 2).mean()))})
        summ.append({"tau": tau, "method": "ri_ci95_coverage", "reject_rate_5pct": np.nan, "reject_rate_10pct": np.nan,
                     "value": g["ri_ci95_covers"].mean()})
    pd.DataFrame(summ).to_csv(out_dir / "monte_carlo_inference.csv", index=False)
    print(pd.DataFrame(summ).to_string())


if __name__ == "__main__":
    main()
