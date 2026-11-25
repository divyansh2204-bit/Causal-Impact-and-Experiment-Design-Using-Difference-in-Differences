"""Panel construction: record -> daily -> weekly commodity x market panel, treatment
assignment, time indicators and coverage-based unit eligibility.

Unit of observation (analysis): commodity x canonical market x week (weeks start Monday).
Outcome: log of the weekly median of the daily modal price (Rs/quintal), where the daily
price is the median modal price across all variety/grade reports for that commodity,
market and date.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import EventWindow

UNIT_COLS = ["commodity_code", "district", "market"]


def daily_prices(records: pd.DataFrame) -> pd.DataFrame:
    """Commodity x market x date median prices across variety/grade reports."""
    req = {"commodity_code", "commodity", "district", "market", "date", "modal_price", "min_price", "max_price"}
    missing = req - set(records.columns)
    if missing:
        raise ValueError(f"records missing columns: {sorted(missing)}")
    if records["modal_price"].isna().any():
        raise ValueError("records contain missing modal prices; clean them first (no imputation)")
    if "market_type" not in records:
        records = records.assign(market_type="unknown")
    g = records.groupby(UNIT_COLS + ["date"], observed=True)
    out = g.agg(
        commodity=("commodity", "first"),
        market_type=("market_type", "first"),
        modal_price=("modal_price", "median"),
        min_price=("min_price", "median"),
        max_price=("max_price", "median"),
        n_reports=("modal_price", "size"),
    ).reset_index()
    return out


def weekly_panel(daily: pd.DataFrame) -> pd.DataFrame:
    """Aggregate daily prices to commodity x market x week (Monday start).

    ``n_days`` records how many trading days contributed; weeks with no reports are simply
    absent (never imputed).
    """
    d = daily.copy()
    d["week"] = d["date"] - pd.to_timedelta(d["date"].dt.dayofweek, unit="D")
    g = d.groupby(UNIT_COLS + ["week"], observed=True)
    out = g.agg(
        commodity=("commodity", "first"),
        market_type=("market_type", "first"),
        price=("modal_price", "median"),
        min_price=("min_price", "median"),
        max_price=("max_price", "median"),
        n_days=("modal_price", "size"),
    ).reset_index()
    out["log_price"] = np.log(out["price"])
    out["unit_id"] = out["commodity_code"].astype(str) + "|" + out["district"] + "|" + out["market"]
    return out


def assign_treatment(panel: pd.DataFrame, treated_code: int) -> pd.DataFrame:
    """Treatment_i = 1 for the treated commodity in every market (national policy)."""
    out = panel.copy()
    out["treated"] = (out["commodity_code"].astype(int) == int(treated_code)).astype(int)
    return out


def add_time_indicators(panel: pd.DataFrame, ev: EventWindow) -> pd.DataFrame:
    """Add period label (pre / anticipation / post / outside), Post_t and event time (weeks)."""
    out = panel.copy()
    w = out["week"]
    period = np.select(
        [
            (w >= ev.pre_start) & (w <= ev.pre_end),
            w.isin(list(ev.anticipation_weeks)),
            (w >= ev.event_week) & (w <= ev.post_end),
        ],
        ["pre", "anticipation", "post"],
        default="outside",
    )
    out["period"] = period
    out["post"] = (out["period"] == "post").astype(int)
    out["event_time"] = ((w - ev.event_week).dt.days // 7).astype(int)
    out["treat_post"] = out["treated"] * out["post"] if "treated" in out else np.nan
    return out


def coverage_table(panel: pd.DataFrame) -> pd.DataFrame:
    """Share of pre and post weeks in which each unit is observed."""
    n_pre = panel.loc[panel.period == "pre", "week"].nunique()
    n_post = panel.loc[panel.period == "post", "week"].nunique()
    obs = panel[panel.period.isin(["pre", "post"])]
    cov = obs.pivot_table(index=["unit_id"] + UNIT_COLS + ["commodity"], columns="period",
                          values="week", aggfunc="nunique", fill_value=0).reset_index()
    for p in ("pre", "post"):
        if p not in cov:
            cov[p] = 0
    cov["pre_coverage"] = cov["pre"] / max(n_pre, 1)
    cov["post_coverage"] = cov["post"] / max(n_post, 1)
    return cov.rename(columns={"pre": "pre_weeks_observed", "post": "post_weeks_observed"})


def eligible_units(panel: pd.DataFrame, commodities: pd.DataFrame, treated_code: int,
                   min_cov: float = 0.6, min_units: int = 3,
                   districts: list[str] | None = None) -> pd.DataFrame:
    """Apply the pre-registered sample rules.

    A unit (commodity x market) is eligible if (i) its commodity is the treated commodity or
    a comparison-eligible vegetable, (ii) its district is an analysis district, and (iii) it
    is observed in >= ``min_cov`` of pre weeks AND >= ``min_cov`` of post weeks. A commodity
    is kept only if it has >= ``min_units`` eligible units. Uses data availability only,
    never outcome values.
    """
    cov = coverage_table(panel)
    elig_codes = set(commodities.loc[commodities["comparison_eligible"].astype(bool), "commodity_code"].astype(int))
    elig_codes.add(int(treated_code))
    cov["commodity_ok"] = cov["commodity_code"].astype(int).isin(elig_codes)
    cov["district_ok"] = cov["district"].isin(districts) if districts else True
    cov["coverage_ok"] = (cov["pre_coverage"] >= min_cov) & (cov["post_coverage"] >= min_cov)
    cov["unit_ok"] = cov["commodity_ok"] & cov["district_ok"] & cov["coverage_ok"]
    n_ok = cov[cov.unit_ok].groupby("commodity_code")["unit_id"].transform("size")
    cov["commodity_units_ok"] = False
    cov.loc[cov.unit_ok, "commodity_units_ok"] = n_ok >= min_units
    cov["eligible"] = cov["unit_ok"] & cov["commodity_units_ok"]
    return cov


def build_event_panel(weekly: pd.DataFrame, commodities: pd.DataFrame, ev: EventWindow,
                      treated_code: int, min_cov: float = 0.6, min_units: int = 3,
                      districts: list[str] | None = None,
                      keep_anticipation: bool = True) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Estimation panel for one event: eligible units, weeks in the event window.

    Returns (panel, coverage). Anticipation weeks are kept (flagged) for the event study;
    the main 2x2 / TWFE estimators drop them via ``period``.
    """
    p = assign_treatment(weekly, treated_code)
    p = add_time_indicators(p, ev)
    cov = eligible_units(p, commodities, treated_code, min_cov, min_units, districts)
    keep_ids = set(cov.loc[cov.eligible, "unit_id"])
    periods = ["pre", "post"] + (["anticipation"] if keep_anticipation else [])
    out = p[p.unit_id.isin(keep_ids) & p.period.isin(periods)].copy()
    out["market_week"] = out["district"] + "|" + out["market"] + "|" + out["week"].dt.strftime("%Y-%m-%d")
    out["market_id"] = out["district"] + "|" + out["market"]
    out["week_id"] = out["week"].dt.strftime("%Y-%m-%d")
    return out.sort_values(["unit_id", "week"]).reset_index(drop=True), cov


def event_time_bins(event_time: pd.Series, width: int, ref: tuple[int, int],
                    pre_min: int, post_max: int, anticipation: tuple[int, ...] = (-2, -1)) -> pd.Series:
    """Map event time (weeks) to labelled bins for the event study.

    Pre-period bins of ``width`` weeks are anchored so that ``ref`` is one bin; a leftover
    stub at the start is merged into the earliest bin. Anticipation weeks get their own bin.
    Post bins of ``width`` weeks start at 0; a leftover stub at the end is merged into the
    last bin.
    """
    lo_ref, hi_ref = ref
    if hi_ref - lo_ref + 1 != width:
        raise ValueError("reference bin must have the bin width")
    labels = {}
    # pre bins, walking backwards from the reference bin
    edges = []
    hi = hi_ref
    while hi - width + 1 >= pre_min:
        edges.append((hi - width + 1, hi))
        hi -= width
    if hi >= pre_min:  # stub -> merge into earliest
        first = edges[-1]
        edges[-1] = (pre_min, first[1])
    for lo_, hi_ in edges:
        for e in range(lo_, hi_ + 1):
            labels[e] = f"[{lo_},{hi_}]"
    for e in anticipation:
        labels[e] = f"antic[{min(anticipation)},{max(anticipation)}]"
    post_edges = []
    lo = 0
    while lo + width - 1 <= post_max:
        post_edges.append((lo, lo + width - 1))
        lo += width
    if lo <= post_max:
        last = post_edges[-1]
        post_edges[-1] = (last[0], post_max)
    for lo_, hi_ in post_edges:
        for e in range(lo_, hi_ + 1):
            labels[e] = f"[{lo_},{hi_}]"
    out = event_time.map(labels)
    if out.isna().any():
        bad = sorted(event_time[out.isna()].unique())
        raise ValueError(f"event times outside bins: {bad}")
    return out


def bin_midpoint(label: str) -> float:
    """Numeric midpoint of a bin label such as '[-6,-3]' or 'antic[-2,-1]'."""
    s = label.replace("antic", "").strip("[]")
    a, b = (int(x) for x in s.split(","))
    return (a + b) / 2
