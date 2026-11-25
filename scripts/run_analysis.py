"""Phases 5-6: pre-registered estimation, inference, event studies and robustness.

Usage:  .venv/bin/python scripts/run_analysis.py [--B 999]
Requires scripts/run_pipeline.py. Writes results/tables/*, results/figures/res_*.png and
results/summary.json. All numbers in the docs come from these files.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from did_analysis import analysis as A  # noqa: E402
from did_analysis import cleaning, panel  # noqa: E402
from did_analysis import plotting as P  # noqa: E402
from did_analysis.config import get_event, load_config, resolve  # noqa: E402
from did_analysis.estimators import fe_ols  # noqa: E402
from did_analysis.inference import placebo_commodity_ri  # noqa: E402

T0 = time.time()


def log(msg: str) -> None:
    print(f"[{time.time() - T0:6.1f}s] {msg}", flush=True)


def save(df: pd.DataFrame, path: Path, floatfmt: str = ".4f") -> None:
    df.to_csv(path.with_suffix(".csv"), index=False)
    path.with_suffix(".md").write_text(df.to_markdown(index=False, floatfmt=floatfmt) + "\n")


def jsonable(o):
    if isinstance(o, dict):
        return {str(k): jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [jsonable(v) for v in o]
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return o


def rebuild_event_panel(records, commodities, ev, cfg, min_cov=None):
    weekly = panel.weekly_panel(panel.daily_prices(records))
    ep, _ = panel.build_event_panel(weekly, commodities, ev, cfg["panel"]["treated_commodity_code"],
                                    min_cov=min_cov or cfg["panel"]["min_unit_week_coverage"],
                                    min_units=cfg["panel"]["min_units_per_commodity"],
                                    districts=cfg["analysis_districts"])
    return ep


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--B", type=int, default=999)
    args = ap.parse_args()
    cfg = load_config()
    P.setup()
    processed = resolve(cfg, "processed_dir")
    tab = resolve(cfg, "results_dir") / "tables"
    fig = resolve(cfg, "results_dir") / "figures"
    commodities = pd.read_csv(resolve(cfg, "commodities"))
    commodities["comparison_eligible"] = commodities["comparison_eligible"].astype(bool)
    name_of = dict(zip(commodities.commodity_code, commodities.canonical_name))
    summary: dict = {}

    ev = get_event(cfg, "primary")
    ep = pd.read_csv(processed / f"event_panel_{ev.name}.csv.gz", parse_dates=["week"])
    s = A.main_sample(ep)

    # ------------------------------------------------------------------ baseline
    log("baseline specifications")
    means, reg, _ = A.baseline_tables(s)
    means.reset_index().rename(columns={"index": "group"}).to_csv(tab / "primary_did_means.csv", index=False)
    (tab / "primary_did_means.md").write_text(means.reset_index().rename(columns={"index": "group"}).to_markdown(index=False, floatfmt=".4f")
                                              + f"\n\nDifference-in-differences of means: {means.attrs['did']:.4f} log points\n")
    save(reg, tab / "primary_regressions")
    ident = A.identifying_units(s)
    summary["primary_sample"] = ident | {"nobs_main": int(len(s)), "weeks_pre": int(s[s.period == 'pre'].week.nunique()),
                                        "weeks_post": int(s[s.period == 'post'].week.nunique())}
    main_row = reg[reg.spec.str.startswith("(3)")].iloc[0]
    summary["primary_main"] = {"estimate": main_row.coef, "pct": A.pct(main_row.coef), "se_unit": main_row.se_unit_cluster,
                               "p_unit": main_row.p_unit_cluster, "nobs": main_row.nobs}
    summary["primary_specs"] = reg[reg.term == "treated:post"][["spec", "coef", "se_unit_cluster", "p_unit_cluster", "pct_effect"]].to_dict("records")

    # ------------------------------------------------------------------ inference
    log("randomisation inference (placebo commodities)")
    ri, pl = A.ri_summary(s, commodities=commodities)
    save(pl.sort_values("estimate"), tab / "primary_placebo_commodities")
    summary["primary_ri"] = ri
    P.placebo_hist(pl.estimate.values, ri["estimate"], fig / "res_01_placebo_commodities_primary.png",
                   "Placebo-commodity distribution: each vegetable 'treated' on 31 Mar 2025",
                   "DiD estimate (log points), unit + market×week FE",
                   labels=pl.canonical_name.tolist(),
                   note=f"Grey: estimate when each comparison vegetable is assigned the treatment (onion dropped). "
                        f"RI p = {ri['p_value_coef']:.3f} (J = {ri['n_placebos']}; smallest attainable p = {ri['min_attainable_p']:.3f}).")
    log("clustering sensitivity and wild bootstrap")
    cs = A.clustering_sensitivity(s, B=args.B)
    cs = pd.concat([cs, pd.DataFrame([
        {"method": "Placebo-commodity RI, |coefficient| (PRIMARY)", "estimate": ri["estimate"], "se": np.nan,
         "p_value": ri["p_value_coef"], "ci95_lower": ri["ci95"][0], "ci95_upper": ri["ci95"][1], "n_clusters": str(ri["n_placebos"] + 1)},
        {"method": "Placebo-commodity RI, |t| (unit-clustered t)", "estimate": ri["estimate"], "se": np.nan,
         "p_value": ri["p_value_t"], "ci95_lower": np.nan, "ci95_upper": np.nan, "n_clusters": str(ri["n_placebos"] + 1)},
        {"method": "Placebo-commodity RI, volatility-standardised", "estimate": ri["estimate"], "se": np.nan,
         "p_value": ri["p_value_standardised"], "ci95_lower": np.nan, "ci95_upper": np.nan, "n_clusters": str(ri["n_placebos"] + 1)},
    ])], ignore_index=True)
    save(cs, tab / "primary_inference_comparison")
    summary["primary_inference"] = cs.to_dict("records")

    log("placebo dates")
    pdt = A.placebo_date_table(s)
    pdt["fake_week"] = (ev.event_week + pd.to_timedelta(pdt.fake_event_time * 7, unit="D")).dt.date.astype(str)
    save(pdt, tab / "primary_placebo_dates")
    summary["primary_placebo_dates"] = {"n": int(len(pdt)), "min": pdt.estimate.min(), "max": pdt.estimate.max(),
                                        "mean_abs": pdt.estimate.abs().mean(),
                                        "share_abs_ge_actual": float((pdt.estimate.abs() >= abs(main_row.coef)).mean())}
    P.placebo_hist(pdt.estimate.values, main_row.coef, fig / "res_02_placebo_dates_primary.png",
                   "In-time placebos: fake event weeks inside the pre-period (pre-period data only)",
                   "DiD estimate (log points), unit + market×week FE", labels=pdt.fake_week.tolist(),
                   note="Each bar re-estimates the main specification on pre-period data (16 Sep 2024 – 16 Mar 2025) with a fake event week; blue line: actual estimate.")

    # ------------------------------------------------------------------ event study
    log("event study (+ placebo-commodity bands)")
    es = A.event_study_bundle(ep, cfg["event_study"]["bin_width_weeks"], tuple(cfg["event_study"]["reference_bin"]))
    save(es["table"], tab / "primary_event_study")
    save(es["weekly"], tab / "primary_event_study_weekly")
    save(es["placebo_walds"].assign(commodity=lambda d: d.commodity_code.map(name_of)), tab / "primary_pretrend_placebo_walds")
    summary["primary_pretrend"] = es["pretest"]
    P.event_study_plot(es["table"], fig / "res_03_event_study_primary.png",
                       "Event study: onion vs comparison vegetables around the 1 Apr 2025 duty withdrawal",
                       ri_band=es["band"],
                       note=f"Unit + market×week FE; 95% CIs from unit-clustered SEs (understate uncertainty; see text). Reference bin [-6,-3]; "
                            f"yellow = announcement/anticipation weeks. Pre-trend Wald p (clustered) = {es['pretest']['p_value']:.3g}; RI p = {es['pretest']['p_ri']:.3f}.")
    wk = es["weekly"].assign(mid=lambda d: d.event_time, kind=lambda d: np.where(d.event_time == -3, "reference",
                             np.where(d.event_time.isin([-2, -1]), "anticipation", np.where(d.event_time < 0, "pre", "post"))),
                             bin=lambda d: d.event_time.astype(str))
    P.event_study_plot(wk, fig / "res_04_event_study_weekly_primary.png",
                       "Weekly event study (unbinned), primary design", note="Reference week −3 (10–16 Mar 2025). 95% CIs, unit-clustered.")

    # ------------------------------------------------------------------ placebo year
    log("placebo year 2026")
    evp = get_event(cfg, "placebo_year")
    epp = pd.read_csv(processed / f"event_panel_{evp.name}.csv.gz", parse_dates=["week"])
    sp = A.main_sample(epp)
    rip, plp = A.ri_summary(sp, commodities=commodities)
    esp = A.event_study_bundle(epp, 4, (-6, -3))
    save(esp["table"], tab / "placebo_year_event_study")
    save(plp, tab / "placebo_year_placebo_commodities")
    both = pl.merge(plp, on="commodity_code", suffixes=("_2025", "_2026"))
    both["diff"] = both.estimate_2025 - both.estimate_2026
    ddd = ri["estimate"] - rip["estimate"]
    summary["placebo_year"] = {"estimate": rip["estimate"], "pct": A.pct(rip["estimate"]), "p_ri": rip["p_value_coef"],
                               "ci95": rip["ci95"], "se_unit": rip["se_cluster"], "n_placebos": rip["n_placebos"],
                               "onion_units": int(sp[sp.treated == 1].unit_id.nunique()),
                               "ddd_2025_minus_2026": ddd, "ddd_pct": A.pct(ddd),
                               "ddd_p_ri": float((1 + (both["diff"].abs() >= abs(ddd)).sum()) / (len(both) + 1)),
                               "ddd_n_placebos": int(len(both)),
                               "ddd_ci95": [ddd - np.sort(both["diff"].abs())[-1], ddd + np.sort(both["diff"].abs())[-1]],
                               "pretrend": esp["pretest"]}
    save(both, tab / "placebo_year_ddd_placebos")
    comp = pd.concat([es["table"].assign(year="2025 (policy)"), esp["table"].assign(year="2026 (placebo year)")])
    save(comp, tab / "event_study_2025_vs_2026")
    P.event_study_compare(es["table"], esp["table"], fig / "res_05_event_study_2025_vs_placebo_2026.png")

    # ------------------------------------------------------------------ differential exposure
    log("differential exposure (Nashik export hub)")
    dx = A.differential_exposure(ep, B=args.B)
    summary["differential_exposure"] = dx["summary"]
    save(dx["placebos"].assign(commodity=lambda d: d.commodity_code.map(name_of)), tab / "exposure_placebo_commodities")

    # ------------------------------------------------------------------ secondary event
    log("secondary event (Sep 2024)")
    evs = get_event(cfg, "secondary")
    eps = pd.read_csv(processed / f"event_panel_{evs.name}.csv.gz", parse_dates=["week"])
    ss = A.main_sample(eps)
    m2, reg2, _ = A.baseline_tables(ss)
    save(reg2, tab / "secondary_regressions")
    ri2, pl2 = A.ri_summary(ss, commodities=commodities)
    save(pl2, tab / "secondary_placebo_commodities")
    es2 = A.event_study_bundle(eps, 4, (-6, -3))
    save(es2["table"], tab / "secondary_event_study")
    summary["secondary"] = {"main": reg2[reg2.spec.str.startswith("(3)")].iloc[0][["coef", "se_unit_cluster", "p_unit_cluster", "pct_effect"]].to_dict(),
                            "ri": ri2, "pretrend": es2["pretest"], "identifying": A.identifying_units(ss)}
    P.event_study_plot(es2["table"], fig / "res_06_event_study_secondary.png",
                       "Secondary design: event study around the 13 Sep 2024 duty cut (40%→20%, MEP removed)",
                       ri_band=es2["band"],
                       note="Event week 0 = 16 Sep 2024; yellow = transition weeks (buffer retail sale from 5 Sep; event Fri 13 Sep). Unit + market×week FE; unit-clustered 95% CIs.")

    # ------------------------------------------------------------------ robustness
    log("robustness: rebuilding alternative panels")
    raw = cleaning.load_raw(resolve(cfg, "raw_dir"), cfg["raw_files"])
    aliases = pd.read_csv(resolve(cfg, "market_aliases"), dtype=str, keep_default_na=False)
    valid, flagged, _ = cleaning.clean_records(raw, aliases, commodities, cfg["cleaning"])
    impossible = [c for c in flagged.columns if c.startswith("flag_") and c != "flag_outlier"]
    keep_out = flagged[~flagged[impossible].any(axis=1) & ~flagged.non_quintal_unit]
    rec_no_outlier, _ = cleaning.resolve_duplicates(keep_out, "median")
    rec_drop_conf, _ = cleaning.resolve_duplicates(flagged[flagged.valid], "drop")

    log("robustness: estimating")
    R = []
    R.append(A.run_spec(s, "MAIN: unit + market×week FE, log price, 22 vegetables", "Main") | {"is_main": True})
    # R1 alternative comparison groups
    for lab, codes in [("R1a potato only", [24]), ("R1b potato + tomato", [24, 78])]:
        sub = s[(s.treated == 1) | s.commodity_code.isin(codes)]
        R.append(A.run_spec(sub, lab, "R1 controls", ri=len(codes) > 1))
    loo = []
    for g in sorted(s[s.treated == 0].commodity_code.unique()):
        r = fe_ols(s[s.commodity_code != g], "log_price", ["treat_post"], fe=A.MAIN_FE, cluster="unit_id")
        loo.append({"dropped": name_of.get(g, g), "estimate": r.params["treat_post"], "se_unit": r.bse["treat_post"]})
    loo = pd.DataFrame(loo)
    save(loo, tab / "robustness_leave_one_commodity_out")
    R.append({"group": "R1 controls", "label": f"R1c leave-one-commodity-out (range of {len(loo)})",
              "estimate": loo.estimate.median(), "lower": loo.estimate.min(), "upper": loo.estimate.max(),
              "note": "point = median, bar = min–max of 22 re-estimates"})
    # R2 windows
    for lab, lo_, hi_ in [("R2a window ±13 weeks", -15, 12), ("R2b window ±8 weeks", -10, 7)]:
        R.append(A.run_spec(s[(s.event_time >= lo_) & (s.event_time <= hi_)], lab, "R2 windows"))
    s2c = s.assign(post_a=s.treat_post * (s.event_time <= 19), post_b=s.treat_post * (s.event_time >= 20))
    r2c = fe_ols(s2c, "log_price", ["post_a", "post_b"], fe=A.MAIN_FE, cluster="unit_id")
    for v, lab in [("post_a", "R2c post weeks 0–19 (Bangladesh import pause)"), ("post_b", "R2c post weeks 20–25 (after resumption)")]:
        ci = r2c.conf_int().loc[v]
        R.append({"group": "R2 windows", "label": lab, "estimate": r2c.params[v], "se_unit": r2c.bse[v], "lower": ci.lower, "upper": ci.upper,
                  "nobs": r2c.nobs})
    # R3 placebo year and DDD (summarised)
    R.append({"group": "R3 placebos", "label": "R3b placebo year 2026 (same calendar dates)", "estimate": rip["estimate"],
              "se_unit": rip["se_cluster"], "lower": rip["estimate"] - 1.96 * rip["se_cluster"], "upper": rip["estimate"] + 1.96 * rip["se_cluster"],
              "p_ri": rip["p_value_coef"], "ri_ci95_lower": rip["ci95"][0], "ri_ci95_upper": rip["ci95"][1]})
    R.append({"group": "R3 placebos", "label": "R3b 2025 minus 2026 (seasonality-differenced)", "estimate": ddd,
              "lower": summary["placebo_year"]["ddd_ci95"][0], "upper": summary["placebo_year"]["ddd_ci95"][1],
              "p_ri": summary["placebo_year"]["ddd_p_ri"], "note": "bar = RI 95% set"})
    # R4 outcomes
    R.append(A.run_spec(s, "R4a price level (Rs/quintal)", "R4 outcome", y="price"))
    R.append(A.run_spec(s.assign(lmin=np.log(s.min_price)), "R4b log minimum price", "R4 outcome", y="lmin"))
    R.append(A.run_spec(s.assign(lmax=np.log(s.max_price)), "R4b log maximum price", "R4 outcome", y="lmax"))
    s_no = A.main_sample(rebuild_event_panel(rec_no_outlier, commodities, ev, cfg))
    R.append(A.run_spec(s_no, "R4c outliers kept (only impossible values dropped)", "R4 outcome"))
    q = s.groupby("commodity_code")["log_price"].transform(lambda x: x.clip(x.quantile(0.01), x.quantile(0.99)))
    R.append(A.run_spec(s.assign(lw=q), "R4d log price winsorised 1/99 within commodity", "R4 outcome", y="lw"))
    # R5 exclusions
    R.append(A.run_spec(s[s.district != "Nashik"], "R5a exclude Nashik", "R5 samples"))
    R.append(A.run_spec(s[s.district != "Kolar"], "R5b exclude Kolar", "R5 samples"))
    R.append(A.run_spec(s[s.market_type != "private"], "R5c exclude private markets", "R5 samples"))
    R.append(A.run_spec(A.main_sample(rebuild_event_panel(valid, commodities, ev, cfg, min_cov=0.8)), "R5d coverage ≥ 80% of weeks", "R5 samples"))
    # R7 anticipation timing
    full = ep.copy()
    full["treat_post"] = full.treated * ((full.period == "post") | (full.period == "anticipation")).astype(int)
    full["post"] = ((full.period == "post") | (full.period == "anticipation")).astype(int)
    R.append(A.run_spec(full, "R7a anticipation weeks counted as post", "R7 timing"))
    full2 = ep.copy()
    full2["post"] = (full2.period == "post").astype(int)
    full2["treat_post"] = full2.treated * full2.post
    R.append(A.run_spec(full2, "R7b anticipation weeks counted as pre", "R7 timing"))
    # R8 duplicates
    R.append(A.run_spec(A.main_sample(rebuild_event_panel(rec_drop_conf, commodities, ev, cfg)), "R8 conflicting duplicates dropped", "R8 cleaning"))
    # R9 daily frequency
    d = panel.daily_prices(valid)
    d["unit_id"] = d.commodity_code.astype(str) + "|" + d.district + "|" + d.market
    d = d[d.unit_id.isin(set(s.unit_id))].copy()
    d["treated"] = (d.commodity_code == 23).astype(int)
    d["period"] = np.select([(d.date >= ev.pre_start) & (d.date <= ev.pre_end), d.date >= ev.event_week],
                            ["pre", "post"], "other")
    d = d[(d.period != "other") & (d.date <= ev.post_end)]
    d["post"] = (d.period == "post").astype(int)
    d["treat_post"] = d.treated * d.post
    d["log_price"] = np.log(d.modal_price)
    d["market_week"] = d.district + "|" + d.market + "|" + d.date.dt.strftime("%Y-%m-%d")  # market x DAY FE
    d["week_id"] = d.date.dt.strftime("%Y-%m-%d")
    d["market_id"] = d.district + "|" + d.market
    R.append(A.run_spec(d, "R9 daily frequency (unit + market×day FE)", "R9 frequency"))
    # R10 trend adjusted
    R.append(A.run_spec(A.trend_adjusted(s), "R10 commodity-specific linear pre-trends removed", "R10 trends"))
    # R11 FE structure
    R.append(A.run_spec(s, "R11 TWFE unit + week FE", "R11 FE", fe=["unit_id", "week_id"]))
    pooled = fe_ols(s.assign(_all=0), "log_price", ["treated", "post", "treat_post"], fe=["_all"], cluster="unit_id")
    ci = pooled.conf_int().loc["treat_post"]
    R.append({"group": "R11 FE", "label": "R11 pooled 2×2 OLS", "estimate": pooled.params["treat_post"], "se_unit": pooled.bse["treat_post"],
              "lower": ci.lower, "upper": ci.upper, "nobs": pooled.nobs})
    rob = pd.DataFrame(R)
    rob["pct"] = np.where(rob.label.str.contains("level"), np.nan, rob.estimate.map(A.pct))
    save(rob, tab / "robustness_summary")
    summary["robustness"] = rob.to_dict("records")
    plot_rob = rob[~rob.label.str.contains("level")].copy()
    plot_rob["is_main"] = plot_rob.get("is_main", False).fillna(False)
    P.forest(plot_rob, fig / "res_07_robustness_forest_primary.png",
             "Robustness of the onion − vegetable differential (primary design)",
             "Estimate (log points); bars = unit-clustered 95% CI unless noted",
             note="Unit-clustered CIs understate uncertainty (one treated commodity); see RI p-values in robustness_summary.csv. Level outcome omitted (different scale).")

    # ------------------------------------------------------------------ simulation figure (if run_simulation.py was run)
    mc = resolve(cfg, "results_dir") / "simulation" / "monte_carlo_inference.csv"
    if mc.exists():
        P.mc_size_plot(pd.read_csv(mc), fig / "res_08_monte_carlo_size_power.png")

    # ------------------------------------------------------------------ interpretation rule
    rule = {
        "ri_p_le_0.10": summary["primary_ri"]["p_value_coef"] <= 0.10,
        "pretrend_ri_not_rejected_at_0.10": summary["primary_pretrend"]["p_ri"] > 0.10,
        "placebo_year_not_within_half_of_main": not (np.sign(rip["estimate"]) == np.sign(ri["estimate"])
                                                     and abs(rip["estimate"]) >= 0.5 * abs(ri["estimate"])),
    }
    rule["all_three_hold"] = all(rule.values())
    summary["interpretation_rule"] = rule
    summary["runtime_seconds"] = time.time() - T0
    summary["bootstrap_B"] = args.B
    (resolve(cfg, "results_dir") / "summary.json").write_text(json.dumps(jsonable(summary), indent=2))
    log("done")
    print(json.dumps(jsonable({k: summary[k] for k in ["primary_main", "primary_ri", "primary_pretrend", "placebo_year", "interpretation_rule"]}), indent=1)[:4000])


if __name__ == "__main__":
    main()
