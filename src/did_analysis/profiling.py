"""Data-profiling and coverage reports for the raw Agmarknet files."""
from __future__ import annotations

import itertools

import numpy as np
import pandas as pd


def raw_file_summary(parsed: pd.DataFrame) -> pd.DataFrame:
    g = parsed.groupby("source_file")
    return pd.DataFrame(
        {
            "district": g["district"].first(),
            "rows": g.size(),
            "first_date": g["date"].min().dt.date,
            "last_date": g["date"].max().dt.date,
            "distinct_dates": g["date"].nunique(),
            "raw_market_names": g["raw_market"].nunique(),
            "commodity_codes": g["commodity_code"].nunique(),
            "commodity_spellings": g["commodity_raw"].nunique(),
            "grades": g["grade"].nunique(),
            "exact_duplicate_rows": g.apply(lambda x: int(x.drop(columns=["source_row"]).duplicated().sum()), include_groups=False),
        }
    ).reset_index()


def monthly_rows(parsed: pd.DataFrame, onion_code: int = 23) -> pd.DataFrame:
    m = parsed.assign(month=parsed["date"].dt.to_period("M").astype(str))
    allr = m.groupby(["district", "month"]).size().rename("rows_all")
    on = m[m["commodity_code"] == onion_code].groupby(["district", "month"]).size().rename("rows_onion")
    days = m.groupby(["district", "month"])["date"].nunique().rename("reporting_days")
    return pd.concat([allr, on, days], axis=1).fillna(0).astype(int).reset_index()


def april_2024_gap(parsed: pd.DataFrame, onion_code: int = 23) -> pd.DataFrame:
    """April-2024 rows relative to the other 2024 months, by district, all and onion."""
    mr = monthly_rows(parsed, onion_code)
    mr = mr[mr["month"].str.startswith("2024")]
    rows = []
    for dist, g in mr.groupby("district"):
        apr = g[g.month == "2024-04"]
        if apr.empty:
            continue
        other = g[g.month != "2024-04"]
        rows.append(
            {
                "district": dist,
                "apr_rows_all": int(apr.rows_all.iloc[0]),
                "other_months_mean_all": round(other.rows_all.mean(), 1),
                "apr_ratio_all": round(apr.rows_all.iloc[0] / other.rows_all.mean(), 3),
                "apr_rows_onion": int(apr.rows_onion.iloc[0]),
                "other_months_mean_onion": round(other.rows_onion.mean(), 1),
                "apr_ratio_onion": round(apr.rows_onion.iloc[0] / other.rows_onion.mean(), 3),
                "apr_reporting_days": int(apr.reporting_days.iloc[0]),
            }
        )
    return pd.DataFrame(rows)


def daily_rows_window(parsed: pd.DataFrame, start: str, end: str, onion_code: int = 23) -> pd.DataFrame:
    w = parsed[(parsed.date >= start) & (parsed.date <= end)]
    a = w.groupby(["date", "district"]).size().unstack(fill_value=0)
    o = w[w.commodity_code == onion_code].groupby(["date", "district"]).size().unstack(fill_value=0)
    o.columns = [f"{c}_onion" for c in o.columns]
    idx = pd.date_range(start, end, freq="D")
    return a.join(o, how="outer").reindex(idx).fillna(0).astype(int).rename_axis("date").reset_index()


def alias_overlap_checks(parsed: pd.DataFrame, aliases: pd.DataFrame) -> pd.DataFrame:
    """For raw names sharing a canonical market (or flagged as uncertain), compare modal prices
    on identical (commodity, variety, grade, date) keys. Identical prices on overlapping keys
    are evidence that two names are the same market reporting twice."""
    key = ["commodity_code", "variety", "grade", "date"]
    rows = []
    groups = aliases.groupby(["district", "canonical_market"])["raw_market"].apply(list)
    for (dist, canon), names in groups.items():
        if len(names) < 2:
            continue
        for a, b in itertools.combinations(names, 2):
            A = parsed[(parsed.district == dist) & (parsed.raw_market == a)][key + ["modal_price"]]
            B = parsed[(parsed.district == dist) & (parsed.raw_market == b)][key + ["modal_price"]]
            m = A.merge(B, on=key)
            rows.append(
                {
                    "district": dist, "canonical_market": canon, "name_a": a, "name_b": b,
                    "overlapping_keys": len(m),
                    "identical_share": round((m.modal_price_x == m.modal_price_y).mean(), 3) if len(m) else np.nan,
                }
            )
    return pd.DataFrame(rows)


def grade_by_month(parsed: pd.DataFrame) -> pd.DataFrame:
    m = parsed.assign(month=parsed["date"].dt.to_period("M").astype(str))
    return pd.crosstab([m.district, m.month], m.grade).reset_index()


def commodity_spellings(parsed: pd.DataFrame) -> pd.DataFrame:
    g = parsed.groupby("commodity_code")["commodity_raw"].agg(lambda s: sorted(s.unique()))
    out = g.reset_index().rename(columns={"commodity_raw": "spellings"})
    out["n_spellings"] = out["spellings"].apply(len)
    out["spellings"] = out["spellings"].apply(" | ".join)
    return out.sort_values("n_spellings", ascending=False)


def flag_summary(flagged: pd.DataFrame) -> pd.DataFrame:
    flags = [c for c in flagged.columns if c.startswith("flag_")] + ["non_quintal_unit"]
    rows = []
    for f in flags:
        sub = flagged[flagged[f]]
        rows.append({
            "flag": f, "rows": int(len(sub)),
            "onion_rows": int((sub.commodity_code == 23).sum()),
            "example_commodities": ", ".join(sub.commodity.value_counts().head(5).index),
        })
    return pd.DataFrame(rows)


def panel_coverage(weekly: pd.DataFrame, start: str, end: str) -> pd.DataFrame:
    """Share of weeks observed per commodity x district between start and end (inclusive)."""
    w = weekly[(weekly.week >= start) & (weekly.week <= end)]
    n_weeks = len(pd.date_range(start, end, freq="W-MON"))
    g = w.groupby(["commodity", "district"]).agg(units=("unit_id", "nunique"), unit_weeks=("unit_id", "size"))
    g["mean_unit_coverage"] = (g["unit_weeks"] / (g["units"] * n_weeks)).round(3)
    return g.reset_index().sort_values(["district", "unit_weeks"], ascending=[True, False])
