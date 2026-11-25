"""Ingestion and record-level cleaning of Agmarknet variety-wise daily price files.

Each step is a pure function on a DataFrame so it can be unit-tested. ``clean_records``
chains them and returns the cleaned records together with a step-by-step audit log.

Nothing is imputed. Records are either kept, flagged, or excluded, and every exclusion
is counted in the audit log.
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

RAW_COLUMNS = [
    "Arrival_Date", "Commodity", "Commodity_Code", "District", "Grade", "Market",
    "Max_Price", "Min_Price", "Modal_Price", "State", "Variety",
]
PRICE_COLS = ["min_price", "max_price", "modal_price"]
RECORD_KEY = ["district", "market", "commodity_code", "variety", "grade", "date"]


# --------------------------------------------------------------------------- ingestion
def read_raw_file(path: str | Path) -> pd.DataFrame:
    """Read one raw CSV as strings (so nothing is silently coerced) and validate columns."""
    path = Path(path)
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    missing = set(RAW_COLUMNS) - set(df.columns)
    if missing:
        raise ValueError(f"{path.name}: missing columns {sorted(missing)}")
    df = df[RAW_COLUMNS].copy()
    df["source_file"] = path.name
    df["source_row"] = np.arange(len(df)) + 2  # 1-based, +1 for the header line
    return df


def load_raw(raw_dir: str | Path, files: dict[str, str]) -> pd.DataFrame:
    """Load all configured raw files. ``files`` maps file name -> expected district."""
    frames = []
    for name, district in files.items():
        df = read_raw_file(Path(raw_dir) / name)
        bad = df["District"].str.strip() != district
        if bad.any():
            raise ValueError(f"{name}: {bad.sum()} rows with District != {district}")
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


# --------------------------------------------------------------------------- parsing
def parse_fields(df: pd.DataFrame, date_format: str = "%d/%m/%Y") -> pd.DataFrame:
    """Parse dates and prices; strip text fields; keep raw market name verbatim."""
    out = pd.DataFrame(
        {
            "source_file": df["source_file"],
            "source_row": df["source_row"],
            "state": df["State"].str.strip(),
            "district": df["District"].str.strip(),
            "raw_market": df["Market"],  # verbatim, including trailing spaces (alias key)
            "commodity_raw": df["Commodity"].str.strip(),
            "commodity_code": pd.to_numeric(df["Commodity_Code"], errors="coerce").astype("Int64"),
            "variety": df["Variety"].str.strip(),
            "grade": df["Grade"].str.strip(),
            "date": pd.to_datetime(df["Arrival_Date"].str.strip(), format=date_format, errors="coerce"),
        }
    )
    for raw, new in [("Min_Price", "min_price"), ("Max_Price", "max_price"), ("Modal_Price", "modal_price")]:
        out[new] = pd.to_numeric(df[raw].str.replace(",", "", regex=False).str.strip(), errors="coerce").astype(float)
    return out


# --------------------------------------------------------------------------- standardisation
def normalise_market_name(name: str) -> str:
    """Whitespace normalisation only (used for diagnostics; the alias table is authoritative)."""
    return re.sub(r"\s+", " ", str(name)).strip()


def apply_market_aliases(df: pd.DataFrame, aliases: pd.DataFrame) -> pd.DataFrame:
    """Map verbatim raw market names to canonical markets using the explicit alias table.

    Raises if any (district, raw_market) pair is not in the table, so new or changed names
    can never be merged silently.
    """
    a = aliases[["district", "raw_market", "canonical_market", "merge_status", "market_type"]]
    out = df.merge(a, on=["district", "raw_market"], how="left", validate="many_to_one")
    unmapped = out["canonical_market"].isna()
    if unmapped.any():
        examples = out.loc[unmapped, ["district", "raw_market"]].drop_duplicates().head(10)
        raise ValueError(f"Unmapped market names (add them to configs/market_aliases.csv):\n{examples}")
    return out.rename(columns={"canonical_market": "market", "merge_status": "market_merge_status"})


def apply_commodity_table(df: pd.DataFrame, commodities: pd.DataFrame) -> pd.DataFrame:
    """Attach canonical commodity name, group, unit basis and eligibility (keyed by code)."""
    c = commodities[["commodity_code", "canonical_name", "group", "unit_basis", "comparison_eligible"]].copy()
    c["commodity_code"] = c["commodity_code"].astype("Int64")
    out = df.merge(c, on="commodity_code", how="left", validate="many_to_one")
    if out["canonical_name"].isna().any():
        codes = out.loc[out["canonical_name"].isna(), "commodity_code"].unique()
        raise ValueError(f"Commodity codes missing from configs/commodities.csv: {codes}")
    return out.rename(columns={"canonical_name": "commodity"})


# --------------------------------------------------------------------------- validity / outliers
def flag_price_validity(df: pd.DataFrame, min_plausible: float = 100.0) -> pd.DataFrame:
    """Add boolean flags for invalid or implausible prices (records are not dropped here)."""
    out = df.copy()
    p = out[PRICE_COLS]
    out["flag_missing_price"] = p.isna().any(axis=1)
    out["flag_nonpositive_price"] = (p <= 0).any(axis=1)
    out["flag_min_gt_max"] = out["min_price"] > out["max_price"]
    out["flag_modal_outside_range"] = (out["modal_price"] < out["min_price"]) | (out["modal_price"] > out["max_price"])
    quintal = out["unit_basis"].eq("rs_per_quintal") if "unit_basis" in out else True
    out["flag_implausible_low"] = quintal & (out["modal_price"] < min_plausible)
    out["flag_bad_date"] = out["date"].isna()
    return out


def flag_outliers(df: pd.DataFrame, log_ratio: float = np.log(5)) -> pd.DataFrame:
    """Flag modal prices far from their commodity-district-month median.

    The reference median is computed on records that passed the validity checks, so a
    single absurd value (e.g. Rs 917,588,483/quintal for onion) cannot move it.
    """
    out = df.copy()
    valid = ~out[[c for c in out.columns if c.startswith("flag_") and c != "flag_outlier"]].any(axis=1)
    month = out["date"].dt.to_period("M")
    ref = (
        out.loc[valid]
        .assign(_m=month[valid])
        .groupby(["commodity_code", "district", "_m"])["modal_price"]
        .median()
        .rename("_ref")
    )
    out = out.assign(_m=month).join(ref, on=["commodity_code", "district", "_m"])
    ratio = np.abs(np.log(out["modal_price"].where(out["modal_price"] > 0) / out["_ref"]))
    out["flag_outlier"] = ratio > log_ratio
    return out.drop(columns=["_m", "_ref"])


# --------------------------------------------------------------------------- duplicates
def resolve_duplicates(df: pd.DataFrame, rule: str = "median") -> tuple[pd.DataFrame, dict[str, int]]:
    """Collapse duplicate reports of the same record key.

    Key = canonical market x commodity code x variety x grade x date. Duplicates arise within
    files and, after alias mapping, from the same market reported under old and new names in
    overlap periods (Nov 2025, Aug-Sep 2026).

    * exact duplicates (identical min/max/modal) -> one record kept;
    * conflicting duplicates (prices differ) -> median of each price (``rule='median'``) or
      the whole key dropped (``rule='drop'``); flagged with ``dup_conflict=True``.
    """
    if rule not in {"median", "drop"}:
        raise ValueError("rule must be 'median' or 'drop'")
    stats: dict[str, int] = {"rows_in": len(df)}
    # exact duplicates on key + prices
    exact = df.duplicated(RECORD_KEY + PRICE_COLS, keep="first")
    stats["exact_duplicates_removed"] = int(exact.sum())
    d = df.loc[~exact].copy()
    size = d.groupby(RECORD_KEY, dropna=False)["modal_price"].transform("size")
    conflict = size > 1
    stats["conflicting_duplicate_rows"] = int(conflict.sum())
    stats["conflicting_duplicate_keys"] = int(d.loc[conflict, RECORD_KEY].drop_duplicates().shape[0])
    single = d.loc[~conflict].assign(dup_conflict=False, n_reports=1)
    if rule == "drop" or not conflict.any():
        merged = single
    else:
        first_cols = [c for c in d.columns if c not in RECORD_KEY + PRICE_COLS]
        agg = {c: "median" for c in PRICE_COLS} | {c: "first" for c in first_cols}
        coll = d.loc[conflict].groupby(RECORD_KEY, dropna=False).agg(agg).reset_index()
        coll["n_reports"] = d.loc[conflict].groupby(RECORD_KEY, dropna=False).size().values
        coll["dup_conflict"] = True
        merged = pd.concat([single, coll], ignore_index=True)
    stats["rows_out"] = len(merged)
    return merged.sort_values(RECORD_KEY).reset_index(drop=True), stats


# --------------------------------------------------------------------------- orchestration
def clean_records(
    raw: pd.DataFrame,
    aliases: pd.DataFrame,
    commodities: pd.DataFrame,
    cfg_cleaning: dict,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Full record-level cleaning. Returns (clean_valid_records, flagged_records, audit_log).

    ``flagged_records`` keeps every row with its flags so coverage and outliers can be
    reported; its ``valid`` column marks rows usable in the analysis (no flag raised and a
    Rs/quintal unit). ``clean_valid_records`` are the valid rows after duplicate resolution.
    """
    log: list[dict] = []

    def note(step: str, n: int, detail: str = "") -> None:
        log.append({"step": step, "rows": int(n), "detail": detail})

    note("raw rows loaded", len(raw))
    df = parse_fields(raw, cfg_cleaning.get("date_format", "%d/%m/%Y"))
    note("unparseable dates", df["date"].isna().sum(), "rows with Arrival_Date not in DD/MM/YYYY")
    df = apply_market_aliases(df, aliases)
    note("raw market names -> canonical markets", df["raw_market"].nunique(),
         f"{df['raw_market'].nunique()} raw names mapped to {df[['district','market']].drop_duplicates().shape[0]} canonical markets")
    df = apply_commodity_table(df, commodities)
    note("commodity spellings -> codes", df["commodity_raw"].nunique(),
         f"{df['commodity_raw'].nunique()} spellings for {df['commodity_code'].nunique()} codes")
    df = flag_price_validity(df, cfg_cleaning.get("min_plausible_price_rs_per_quintal", 100))
    df = flag_outliers(df, cfg_cleaning.get("outlier_log_ratio", np.log(5)))
    for f in [c for c in df.columns if c.startswith("flag_")]:
        note(f, df[f].sum())
    df["non_quintal_unit"] = ~df["unit_basis"].eq("rs_per_quintal")
    note("non Rs/quintal unit (excluded, never mixed)", df["non_quintal_unit"].sum())
    flags = [c for c in df.columns if c.startswith("flag_")]
    df["valid"] = ~df[flags].any(axis=1) & ~df["non_quintal_unit"]
    note("valid rows before de-duplication", df["valid"].sum())
    valid, stats = resolve_duplicates(df.loc[df["valid"]], cfg_cleaning.get("conflicting_duplicate_rule", "median"))
    for k, v in stats.items():
        note(f"dedup: {k}", v)
    note("clean valid records", len(valid))
    return valid, df, pd.DataFrame(log)
