"""Event-study (dynamic DiD) estimation with binned event time."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .estimators import Absorber, FEResult, fe_ols
from .panel import bin_midpoint, event_time_bins


def add_bins(panel: pd.DataFrame, width: int, ref: tuple[int, int],
             anticipation: tuple[int, ...] = (-2, -1)) -> pd.DataFrame:
    et = panel["event_time"]
    out = panel.copy()
    out["et_bin"] = event_time_bins(et, width, tuple(ref), int(et.min()), int(et.max()), anticipation)
    return out


def _bin_columns(panel: pd.DataFrame, ref_label: str, treated_col: str = "treated") -> tuple[pd.DataFrame, list[str], dict]:
    labels = sorted(panel["et_bin"].unique(), key=bin_midpoint)
    cols, mapping = [], {}
    out = panel.copy()
    for lab in labels:
        if lab == ref_label:
            continue
        name = "es_" + lab.replace("[", "").replace("]", "").replace(",", "_").replace("-", "m")
        out[name] = ((out["et_bin"] == lab) & (out[treated_col] == 1)).astype(float)
        cols.append(name)
        mapping[name] = lab
    return out, cols, mapping


def estimate_event_study(panel: pd.DataFrame, fe: list[str], width: int = 4, ref: tuple[int, int] = (-6, -3),
                         anticipation: tuple[int, ...] = (-2, -1), y: str = "log_price",
                         cluster: str | list[str] = "unit_id") -> tuple[pd.DataFrame, FEResult, dict]:
    """Binned event study. Returns (coefficient table, fit, pre-trend Wald test).

    The reference bin's coefficient is normalised to zero and included in the table.
    The pre-trend test is a joint Wald test that all *pre* bins (excluding anticipation and
    the reference) are zero.
    """
    p = add_bins(panel, width, ref, anticipation)
    ref_label = f"[{ref[0]},{ref[1]}]"
    p, cols, mapping = _bin_columns(p, ref_label)
    fit = fe_ols(p, y, cols, fe=fe, cluster=cluster)
    ci = fit.conf_int()
    rows = [{"bin": ref_label, "mid": bin_midpoint(ref_label), "coef": 0.0, "se": 0.0, "lower": 0.0, "upper": 0.0,
             "kind": "reference"}]
    for c in cols:
        lab = mapping[c]
        kind = "anticipation" if lab.startswith("antic") else ("pre" if bin_midpoint(lab) < 0 else "post")
        rows.append({"bin": lab, "mid": bin_midpoint(lab), "coef": fit.params[c], "se": fit.bse[c],
                     "lower": ci.loc[c, "lower"], "upper": ci.loc[c, "upper"], "kind": kind})
    tab = pd.DataFrame(rows).sort_values("mid").reset_index(drop=True)
    pre_cols = [c for c in cols if not mapping[c].startswith("antic") and bin_midpoint(mapping[c]) < 0]
    pretest = fit.wald(pre_cols) if pre_cols else {}
    pretest["bins"] = [mapping[c] for c in pre_cols]
    return tab, fit, pretest


def weekly_event_study(panel: pd.DataFrame, fe: list[str], ref_week: int = -3, y: str = "log_price",
                       cluster: str = "unit_id") -> pd.DataFrame:
    """Unbinned weekly event study (supplementary)."""
    p = panel.copy()
    weeks = sorted(w for w in p["event_time"].unique() if w != ref_week)
    cols = []
    for w in weeks:
        name = f"w_{'m' if w < 0 else ''}{abs(w)}"
        p[name] = ((p["event_time"] == w) & (p["treated"] == 1)).astype(float)
        cols.append(name)
    fit = fe_ols(p, y, cols, fe=fe, cluster=cluster)
    ci = fit.conf_int()
    tab = pd.DataFrame({"event_time": weeks, "coef": fit.params.values, "se": fit.bse.values,
                        "lower": ci["lower"].values, "upper": ci["upper"].values})
    ref = pd.DataFrame({"event_time": [ref_week], "coef": [0.0], "se": [0.0], "lower": [0.0], "upper": [0.0]})
    return pd.concat([tab, ref]).sort_values("event_time").reset_index(drop=True)


def pretrend_ri(panel: pd.DataFrame, fe: list[str], width: int = 4, ref: tuple[int, int] = (-6, -3),
                anticipation: tuple[int, ...] = (-2, -1), y: str = "log_price",
                cluster: str = "unit_id", group_col: str = "commodity_code") -> dict:
    """Randomisation-inference version of the pre-trend test: rank of the treated commodity's
    pre-bin Wald statistic among placebo commodities (each treated in turn, onion dropped)."""
    _, _, actual = estimate_event_study(panel, fe, width, ref, anticipation, y, cluster)
    ctrl = panel[panel["treated"] == 0]
    stats_ = []
    for g in sorted(ctrl[group_col].unique()):
        pp = ctrl.assign(treated=(ctrl[group_col] == g).astype(int))
        _, _, w = estimate_event_study(pp, fe, width, ref, anticipation, y, cluster)
        stats_.append({group_col: g, "wald": w["wald"], "p_cluster": w["p_value"]})
    st = pd.DataFrame(stats_)
    J = len(st)
    p = (1 + (st["wald"] >= actual["wald"]).sum()) / (J + 1)
    return {"wald": actual["wald"], "p_cluster": actual["p_value"], "p_ri": float(p), "n_placebos": J, "placebos": st}
