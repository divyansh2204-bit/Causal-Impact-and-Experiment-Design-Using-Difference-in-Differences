"""High-level analysis routines that combine estimators and inference for one event panel.

Every function returns plain DataFrames / dicts so scripts and notebooks can save or show
them. Nothing here chooses specifications based on results: the menu below is the
pre-registered one (docs/RESEARCH_DESIGN.md).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .estimators import did_2x2, did_means_table, estimate_did, fe_ols
from .event_study import add_bins, estimate_event_study, weekly_event_study
from .inference import placebo_commodity_ri, placebo_dates, wild_cluster_bootstrap

MAIN_FE = ["unit_id", "market_week"]


def pct(b: float) -> float:
    """Log-point coefficient -> percentage effect."""
    return 100 * (np.exp(b) - 1)


def main_sample(ep: pd.DataFrame) -> pd.DataFrame:
    """Pre and post weeks only (anticipation weeks excluded), with D = Treated x Post."""
    s = ep[ep.period.isin(["pre", "post"])].copy()
    s["treat_post"] = s["treated"] * s["post"]
    return s.reset_index(drop=True)


def identifying_units(s: pd.DataFrame) -> dict:
    """With market x week FE, only markets that trade both onion and comparison commodities
    identify beta. Count them."""
    by_mkt = s.groupby("market_id")["treated"].agg(["min", "max"])
    mixed = by_mkt[(by_mkt["min"] == 0) & (by_mkt["max"] == 1)].index
    t = s[s.treated == 1]
    return {
        "onion_units_total": int(t.unit_id.nunique()),
        "onion_units_identifying_with_market_week_fe": int(t[t.market_id.isin(mixed)].unit_id.nunique()),
        "markets_with_onion_and_controls": int(len(mixed)),
        "onion_only_markets": sorted(set(t.market_id) - set(mixed)),
        "comparison_units": int(s[s.treated == 0].unit_id.nunique()),
        "comparison_commodities": int(s[s.treated == 0].commodity_code.nunique()),
    }


# --------------------------------------------------------------------------- baseline tables
def baseline_tables(s: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, object]:
    """2x2 means table, regression table for the three pre-registered specs (unit-clustered)."""
    means = did_means_table(s)
    sm = did_2x2(s, cluster="unit_id")
    rows = []
    for name in ["treated", "post", "treated:post", "Intercept"]:
        rows.append({"spec": "(1) pooled 2x2 OLS", "term": name, "coef": sm.params[name], "se_unit_cluster": sm.bse[name],
                     "p_unit_cluster": sm.pvalues[name], "nobs": int(sm.nobs), "fixed_effects": "none"})
    for spec, label, fe_txt in [("twfe_unit_week", "(2) TWFE unit + week FE", "unit, week"),
                                ("unit_marketweek", "(3) MAIN unit + market×week FE", "unit, market×week")]:
        r = estimate_did(s, spec, cluster="unit_id")
        rows.append({"spec": label, "term": "treated:post", "coef": r.params["treat_post"],
                     "se_unit_cluster": r.bse["treat_post"], "p_unit_cluster": r.pvalues["treat_post"],
                     "nobs": r.nobs, "fixed_effects": fe_txt})
    tab = pd.DataFrame(rows)
    tab["pct_effect"] = np.where(tab.term == "treated:post", tab.coef.map(pct), np.nan)
    return means, tab, sm


# --------------------------------------------------------------------------- inference menu
def clustering_sensitivity(s: pd.DataFrame, B: int = 999, seed: int = 1) -> pd.DataFrame:
    rows = []
    menu = [
        ("IID (not valid; comparison only)", None),
        ("Cluster: unit (commodity×market)", "unit_id"),
        ("Cluster: market", "market_id"),
        ("Cluster: commodity (1 treated cluster; unreliable)", "commodity_code"),
        ("Two-way: unit and week", ["unit_id", "week_id"]),
        ("Two-way: market and week", ["market_id", "week_id"]),
    ]
    for label, cl in menu:
        r = fe_ols(s, "log_price", ["treat_post"], fe=MAIN_FE, cluster=cl)
        ci = r.conf_int().loc["treat_post"]
        rows.append({"method": label, "estimate": r.params["treat_post"], "se": r.bse["treat_post"],
                     "p_value": r.pvalues["treat_post"], "ci95_lower": ci.lower, "ci95_upper": ci.upper,
                     "n_clusters": ",".join(str(v) for v in r.n_clusters.values()) or ""})
    for label, cl in [("Wild cluster restricted bootstrap, commodity (Webb, 1 treated cluster; unreliable)", "commodity_code"),
                      ("Wild cluster restricted bootstrap, market (Webb)", "market_id")]:
        w = wild_cluster_bootstrap(s, "log_price", "treat_post", MAIN_FE, cl, B=B, seed=seed)
        rows.append({"method": label, "estimate": w["estimate"], "se": np.nan, "p_value": w["p_value"],
                     "ci95_lower": np.nan, "ci95_upper": np.nan, "n_clusters": str(w["n_clusters"])})
    return pd.DataFrame(rows)


def ri_summary(s: pd.DataFrame, fe: list[str] | None = None, commodities: pd.DataFrame | None = None) -> tuple[dict, pd.DataFrame]:
    ri = placebo_commodity_ri(s, fe or MAIN_FE)
    pl = ri.pop("placebos")
    if commodities is not None:
        pl = pl.merge(commodities[["commodity_code", "canonical_name"]], on="commodity_code", how="left")
    ri["ci90"] = ri["ci"][0.10]
    ri["ci95"] = ri["ci"][0.05]
    del ri["ci"]
    return ri, pl


def placebo_date_table(s: pd.DataFrame, min_side: int = 8) -> pd.DataFrame:
    pre = s[s.period == "pre"].reset_index(drop=True)
    lo, hi = int(pre.event_time.min()), int(pre.event_time.max())
    ks = list(range(lo + min_side, hi - min_side + 2))
    return placebo_dates(pre, MAIN_FE, ks)


# --------------------------------------------------------------------------- event study
def event_study_bundle(ep: pd.DataFrame, width: int, ref: tuple[int, int], anticipation=(-2, -1)) -> dict:
    tab, fit, pre = estimate_event_study(ep, MAIN_FE, width, ref, anticipation)
    weekly = weekly_event_study(ep, MAIN_FE, ref_week=ref[1])
    # placebo-commodity event studies: band and RI pre-trend test
    ctrl = ep[ep.treated == 0]
    bands, walds = [], []
    for g in sorted(ctrl.commodity_code.unique()):
        pp = ctrl.assign(treated=(ctrl.commodity_code == g).astype(int))
        t, _, w = estimate_event_study(pp, MAIN_FE, width, ref, anticipation)
        bands.append(t.assign(commodity_code=g))
        walds.append({"commodity_code": g, "wald": w["wald"], "p_cluster": w["p_value"]})
    bands = pd.concat(bands)
    band = bands.groupby(["bin", "mid"])["coef"].quantile([0.05, 0.95]).unstack().reset_index()
    band.columns = ["bin", "mid", "lo", "hi"]
    walds = pd.DataFrame(walds)
    p_ri = (1 + (walds.wald >= pre["wald"]).sum()) / (len(walds) + 1)
    # RI p-value per bin: share of placebo |coef| >= onion |coef|
    rank = []
    for b, g in bands.groupby("bin"):
        oc = tab.set_index("bin").loc[b, "coef"]
        rank.append({"bin": b, "p_ri_bin": (1 + (g.coef.abs() >= abs(oc)).sum()) / (len(g) + 1)})
    tab = tab.merge(pd.DataFrame(rank), on="bin", how="left")
    tab.loc[tab.kind == "reference", "p_ri_bin"] = np.nan
    pre_out = {k: v for k, v in pre.items()}
    pre_out["p_ri"] = float(p_ri)
    pre_out["n_placebos"] = len(walds)
    return {"table": tab, "weekly": weekly, "pretest": pre_out, "band": band, "placebo_walds": walds,
            "placebo_bins": bands}


# --------------------------------------------------------------------------- differential exposure
def differential_exposure(ep: pd.DataFrame, exposed_district: str = "Nashik", B: int = 999, seed: int = 2) -> dict:
    """Triple difference: onion x Nashik x post, with unit, market x week and commodity x week FE."""
    s = main_sample(ep)
    s["commodity_week"] = s.commodity_code.astype(str) + "|" + s.week_id
    s["exp_post"] = (s.district == exposed_district).astype(int) * s.post
    s["d3"] = s.treated * s.exp_post
    fe = ["unit_id", "market_week", "commodity_week"]
    out = {}
    for cl in ["unit_id", "market_id"]:
        r = fe_ols(s, "log_price", ["d3"], fe=fe, cluster=cl)
        out[f"se_{cl}"] = float(r.bse["d3"])
        out[f"p_{cl}"] = float(r.pvalues["d3"])
        out["estimate"] = float(r.params["d3"])
    w = wild_cluster_bootstrap(s, "log_price", "d3", fe, "market_id", B=B, seed=seed)
    out["p_wcr_market"] = w["p_value"]
    out["n_market_clusters"] = w["n_clusters"]
    # placebo commodities: replace onion by each vegetable j (onion dropped)
    ctrl = s[s.treated == 0]
    pl = []
    for g in sorted(ctrl.commodity_code.unique()):
        c = ctrl.assign(d3=(ctrl.commodity_code == g).astype(int) * ctrl.exp_post)
        if c.loc[c.commodity_code == g, "district"].eq(exposed_district).sum() == 0 or \
           c.loc[c.commodity_code == g, "district"].ne(exposed_district).sum() == 0:
            continue
        pl.append({"commodity_code": g, "estimate": float(fe_ols(c, "log_price", ["d3"], fe=fe).params["d3"])})
    pl = pd.DataFrame(pl)
    out["n_placebos"] = len(pl)
    out["p_ri"] = float((1 + (pl.estimate.abs() >= abs(out["estimate"])).sum()) / (len(pl) + 1))
    t = s[s.treated == 1]
    out["onion_units_exposed"] = int(t[t.district == exposed_district].unit_id.nunique())
    out["onion_units_other"] = int(t[t.district != exposed_district].unit_id.nunique())
    return {"summary": out, "placebos": pl}


# --------------------------------------------------------------------------- robustness helpers
def run_spec(s: pd.DataFrame, label: str, group: str, d: str = "treat_post", fe=None, ri: bool = True,
             y: str = "log_price") -> dict:
    fe = fe or MAIN_FE
    s = s.assign(log_price=s[y]) if y != "log_price" else s
    r = fe_ols(s, "log_price", [d], fe=fe, cluster="unit_id")
    ci = r.conf_int().loc[d]
    row = {"group": group, "label": label, "estimate": r.params[d], "se_unit": r.bse[d],
           "lower": ci.lower, "upper": ci.upper, "nobs": r.nobs,
           "onion_units": int(s[s.treated == 1].unit_id.nunique()),
           "comparison_commodities": int(s[s.treated == 0].commodity_code.nunique())}
    if ri and d == "treat_post":
        rr = placebo_commodity_ri(s, fe)
        row.update({"p_ri": rr["p_value_coef"], "p_ri_t": rr["p_value_t"], "ri_ci95_lower": rr["ci"][0.05][0],
                    "ri_ci95_upper": rr["ci"][0.05][1], "n_placebos": rr["n_placebos"]})
    return row


def trend_adjusted(s: pd.DataFrame) -> pd.DataFrame:
    """Remove an onion-specific linear trend estimated on the pre-period only (R10).

    Each commodity gets its own pre-period linear trend relative to its market-weeks so the
    placebo commodities are treated identically to onion in RI.
    """
    out = s.copy()
    pre = s[s.period == "pre"]
    adj = np.zeros(len(s))
    for g in s.commodity_code.unique():
        p = pre.assign(trend=(pre.commodity_code == g).astype(float) * pre.event_time)
        gam = fe_ols(p, "log_price", ["trend"], fe=MAIN_FE).params["trend"]
        m = (s.commodity_code == g).to_numpy()
        adj[m] = gam * s.event_time.to_numpy()[m]
    # subtracting each commodity's own trend; market x week FE absorb the common component
    out["log_price"] = s["log_price"] - adj
    return out
