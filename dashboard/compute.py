"""Live computations for the dashboard.

Every number here is produced by the project's own functions in ``src/did_analysis``,
applied to the committed event panels, with the same arguments as
``scripts/run_analysis.py``. Nothing is re-implemented; this module only calls,
caches and reshapes.

Caching: the app is read-only, so results are shared between sessions.
``st.cache_resource`` holds the fixed published bundles (computed once per server
process); ``st.cache_data`` holds the keyed sensitivity-explorer results.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st

import data as D
from did_analysis import analysis as A
from did_analysis.estimators import RegressionInputError, fe_ols
from did_analysis.inference import placebo_commodity_ri

MAIN_FE = A.MAIN_FE  # ["unit_id", "market_week"]

# Same menu, labels and order as analysis.clustering_sensitivity (the wild bootstrap rows of that
# function are not re-run live; they are read from the saved table).
CLUSTER_MENU = [
    ("IID (not valid; comparison only)", None),
    ("Cluster: unit (commodity×market)", "unit_id"),
    ("Cluster: market", "market_id"),
    ("Cluster: commodity (1 treated cluster; unreliable)", "commodity_code"),
    ("Two-way: unit and week", ["unit_id", "week_id"]),
    ("Two-way: market and week", ["market_id", "week_id"]),
]

# Fixed-effect structures offered in the sensitivity explorer. Both are pre-registered
# specifications (MAIN and the R11 TWFE check); the pooled 2x2 has no single-regressor RI form.
FE_CHOICES = {
    "MAIN: unit + market×week FE": ["unit_id", "market_week"],
    "TWFE: unit + week FE": ["unit_id", "week_id"],
}
MIN_PLACEBOS = 5


def _es_args() -> tuple[int, tuple[int, int]]:
    cfg = D.config()["event_study"]
    return int(cfg["bin_width_weeks"]), tuple(int(x) for x in cfg["reference_bin"])


# --------------------------------------------------------------------------- samples
@st.cache_resource(show_spinner=False)
def main_sample(key: str = "primary") -> pd.DataFrame:
    """analysis.main_sample of a committed event panel (pre + post weeks, D = Treated x Post)."""
    return A.main_sample(D.event_panel(key))


# --------------------------------------------------------------------------- baseline
@st.cache_resource(show_spinner="Estimating the pre-registered specifications…")
def baseline(key: str = "primary") -> dict:
    """2x2 means table, the three pre-registered specifications and the identifying sample."""
    s = main_sample(key)
    means, reg, _ = A.baseline_tables(s)
    main = reg[reg.spec.str.startswith("(3)")].iloc[0]
    return {
        "means": means,
        "means_did": float(means.attrs["did"]),
        "regressions": reg,
        "main": {"estimate": float(main.coef), "pct": float(A.pct(main.coef)), "se_unit": float(main.se_unit_cluster),
                 "p_unit": float(main.p_unit_cluster), "nobs": int(main.nobs)},
        "ident": A.identifying_units(s),
        "nobs": int(len(s)),
        "weeks_pre": int(s[s.period == "pre"].week.nunique()),
        "weeks_post": int(s[s.period == "post"].week.nunique()),
    }


# --------------------------------------------------------------------------- inference
@st.cache_resource(show_spinner="Running placebo-commodity randomisation inference…")
def ri(key: str = "primary") -> dict:
    """analysis.ri_summary: placebo-commodity RI with test-inversion confidence sets."""
    res, placebos = A.ri_summary(main_sample(key), commodities=D.commodities())
    return {"summary": res, "placebos": placebos}


@st.cache_resource(show_spinner="Re-estimating with alternative clustered variances…")
def clustering_live() -> pd.DataFrame:
    """The non-bootstrap rows of analysis.clustering_sensitivity, computed live."""
    s = main_sample("primary")
    rows = []
    for label, cl in CLUSTER_MENU:
        r = fe_ols(s, "log_price", ["treat_post"], fe=MAIN_FE, cluster=cl)
        ci = r.conf_int().loc["treat_post"]
        rows.append({"method": label, "estimate": float(r.params["treat_post"]), "se": float(r.bse["treat_post"]),
                     "p_value": float(r.pvalues["treat_post"]), "ci95_lower": float(ci.lower),
                     "ci95_upper": float(ci.upper),
                     "n_clusters": ",".join(str(v) for v in r.n_clusters.values()) or ""})
    return pd.DataFrame(rows)


@st.cache_resource(show_spinner="Estimating in-time placebo dates…")
def placebo_dates() -> pd.DataFrame:
    """analysis.placebo_date_table on the primary sample, with the fake week added as in run_analysis.py."""
    ev = D.event("primary")
    pdt = A.placebo_date_table(main_sample("primary"))
    pdt["fake_week"] = (ev.event_week + pd.to_timedelta(pdt.fake_event_time * 7, unit="D")).dt.date.astype(str)
    return pdt


# --------------------------------------------------------------------------- event studies
@st.cache_resource(show_spinner="Estimating the event study and its placebo-commodity band (runs once)…")
def event_study(key: str = "primary") -> dict:
    """analysis.event_study_bundle: binned + weekly event study, placebo band, pre-trend Wald and RI."""
    width, ref = _es_args()
    return A.event_study_bundle(D.event_panel(key), width, ref)


def placebo_year_comparison() -> pd.DataFrame:
    """2025 vs 2026 binned event studies, stacked as in results/tables/event_study_2025_vs_2026.csv."""
    return pd.concat([event_study("primary")["table"].assign(year="2025 (policy)"),
                      event_study("placebo_year")["table"].assign(year="2026 (placebo year)")])


def all_bundles() -> None:
    """Compute every cached published bundle (used to warm the cache and in tests)."""
    for key in ("primary", "placebo_year", "secondary"):
        baseline(key)
        ri(key)
        event_study(key)
    clustering_live()
    placebo_dates()


# --------------------------------------------------------------------------- sensitivity explorer
def subset_primary_panel(codes: tuple[int, ...], districts: tuple[str, ...], post_weeks: int) -> pd.DataFrame:
    """Subset the committed primary event panel. Eligibility rules are NOT re-applied."""
    ep = D.event_panel("primary")
    keep = ((ep.treated == 1) | ep.commodity_code.isin(codes)) & ep.district.isin(districts)
    keep &= ~((ep.period == "post") & (ep.event_time >= post_weeks))
    return ep[keep]


@st.cache_data(show_spinner="Re-estimating…", max_entries=64)
def sensitivity(codes: tuple[int, ...], districts: tuple[str, ...], post_weeks: int, fe_label: str) -> dict:
    """Estimate, unit-clustered SE and placebo-commodity RI on a user-chosen subset."""
    fe = FE_CHOICES[fe_label]
    s = A.main_sample(subset_primary_panel(tuple(codes), tuple(districts), int(post_weeks)))
    out: dict = {"warnings": [], "nobs": int(len(s)), "fe": fe}
    onion = s[s.treated == 1]
    ctrl = s[s.treated == 0]
    out["onion_units"] = int(onion.unit_id.nunique())
    out["comparison_commodities"] = int(ctrl.commodity_code.nunique())
    if onion.empty or ctrl.empty or s.post.nunique() < 2:
        out["warnings"].append("The selection leaves no onion units, no comparison units, or no pre/post contrast.")
        return out
    ident = A.identifying_units(s)
    out["identifying_onion_units"] = ident["onion_units_identifying_with_market_week_fe"] if "market_week" in fe \
        else out["onion_units"]
    if out["identifying_onion_units"] == 0:
        out["warnings"].append("With market×week fixed effects no onion unit is in a market that also reports a "
                               "selected vegetable, so the estimate is not identified.")
        return out
    try:
        r = fe_ols(s, "log_price", ["treat_post"], fe=fe, cluster="unit_id")
    except RegressionInputError as e:
        out["warnings"].append(f"Regression not estimable on this selection: {e}")
        return out
    b = float(r.params["treat_post"])
    out.update({"estimate": b, "pct": float(A.pct(b)), "se_unit": float(r.bse["treat_post"]),
                "min_attainable_p": 1 / (out["comparison_commodities"] + 1)})
    if out["comparison_commodities"] < MIN_PLACEBOS:
        out["warnings"].append(f"Fewer than {MIN_PLACEBOS} placebo commodities remain, so no RI p-value is shown.")
        return out
    rr = placebo_commodity_ri(s, fe)
    out.update({"n_placebos": int(rr["n_placebos"]), "p_ri": float(rr["p_value_coef"]), "p_ri_t": float(rr["p_value_t"]),
                "ri_ci95": tuple(float(x) for x in rr["ci"][0.05]), "min_attainable_p": float(rr["min_attainable_p"])})
    return out


def pct(b: float) -> float:
    return float(A.pct(b))


def finite(x) -> bool:
    return x is not None and np.isfinite(x)
