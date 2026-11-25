import numpy as np
import pandas as pd
import pytest
from conftest import ROOT, needs_raw

from did_analysis import cleaning


def test_parse_fields_dates_and_prices(raw_rows):
    p = cleaning.parse_fields(raw_rows)
    assert p["date"].iloc[0] == pd.Timestamp("2025-04-01")  # DD/MM/YYYY, not MM/DD
    assert p["modal_price"].dtype.kind == "f"
    assert p["raw_market"].iloc[4] == "APMC Nasik "  # verbatim, trailing space kept


def test_bad_date_becomes_nat_and_is_flagged(raw_rows, alias_table, commodity_table):
    raw_rows.loc[0, "Arrival_Date"] = "2025-04-01"
    p = cleaning.parse_fields(raw_rows)
    assert p["date"].isna().iloc[0]
    p = cleaning.apply_commodity_table(cleaning.apply_market_aliases(p, alias_table), commodity_table)
    assert cleaning.flag_price_validity(p)["flag_bad_date"].iloc[0]


def test_alias_mapping_merges_renamed_markets(raw_rows, alias_table):
    p = cleaning.apply_market_aliases(cleaning.parse_fields(raw_rows), alias_table)
    assert set(p["market"]) == {"Nasik"}


def test_alias_mapping_refuses_unknown_names(raw_rows, alias_table):
    raw_rows.loc[0, "Market"] = "Some New Market"
    with pytest.raises(ValueError, match="Unmapped market"):
        cleaning.apply_market_aliases(cleaning.parse_fields(raw_rows), alias_table)


def test_price_validity_flags(raw_rows, alias_table, commodity_table):
    p = cleaning.parse_fields(raw_rows)
    p = cleaning.apply_commodity_table(cleaning.apply_market_aliases(p, alias_table), commodity_table)
    bad = p.copy()
    bad.loc[0, "min_price"] = 2000  # min > max
    bad.loc[1, "modal_price"] = 5000  # outside range
    bad.loc[2, "modal_price"] = 50  # implausible for Rs/quintal
    fl = cleaning.flag_price_validity(bad)
    assert fl.loc[0, "flag_min_gt_max"] and fl.loc[1, "flag_modal_outside_range"] and fl.loc[2, "flag_implausible_low"]


def test_outlier_flag_with_reference():
    df = pd.DataFrame({
        "commodity_code": [23] * 6, "district": ["Nashik"] * 6,
        "date": pd.to_datetime(["2025-04-0%d" % i for i in range(1, 7)]),
        "modal_price": [1000, 1100, 1050, 990, 1020, 917588483.0],
        "min_price": [900] * 5 + [917588483.0], "max_price": [1200] * 5 + [917588483.0],
        "unit_basis": ["rs_per_quintal"] * 6,
    })
    f = cleaning.flag_outliers(cleaning.flag_price_validity(df))
    assert f["flag_outlier"].tolist() == [False] * 5 + [True]


def test_duplicates_exact_and_conflicting(raw_rows, alias_table, commodity_table):
    p = cleaning.parse_fields(raw_rows.iloc[:4])
    p = cleaning.apply_commodity_table(cleaning.apply_market_aliases(p, alias_table), commodity_table)
    out, stats = cleaning.resolve_duplicates(p, "median")
    assert stats["exact_duplicates_removed"] == 1  # Nasik vs Nasik APMC, identical prices
    assert stats["conflicting_duplicate_keys"] == 1  # 1300 vs 1400 same key
    onion = out[(out.commodity_code == 23)]
    assert len(onion) == 1 and onion["modal_price"].iloc[0] == 1350 and onion["dup_conflict"].iloc[0]
    out2, _ = cleaning.resolve_duplicates(p, "drop")
    assert (out2.commodity_code == 23).sum() == 0


def test_resolve_duplicates_rejects_bad_rule(raw_rows):
    with pytest.raises(ValueError):
        cleaning.resolve_duplicates(cleaning.parse_fields(raw_rows), "mean")


@needs_raw
def test_alias_table_covers_every_raw_market_name():
    from did_analysis.config import load_config
    cfg = load_config()
    raw = cleaning.load_raw(ROOT / "data" / "raw", cfg["raw_files"])
    aliases = pd.read_csv(ROOT / "configs" / "market_aliases.csv", dtype=str, keep_default_na=False)
    pairs = set(zip(raw["District"].str.strip(), raw["Market"]))
    table = set(zip(aliases["district"], aliases["raw_market"]))
    assert pairs <= table
    assert not aliases.duplicated(["district", "raw_market"]).any()
    # uncertain merges are never merged into an existing canonical market
    unc = aliases[aliases.merge_status == "uncertain_not_merged"]
    certain = aliases[aliases.merge_status != "uncertain_not_merged"]
    assert not set(unc.canonical_market) & set(certain.canonical_market)


def test_commodity_table_never_mixes_units():
    c = pd.read_csv(ROOT / "configs" / "commodities.csv")
    elig = c[c.comparison_eligible]
    assert (elig.unit_basis == "rs_per_quintal").all()
    assert not elig.commodity_code.isin([23, 358, 25]).any()  # onion, onion green, garlic
    assert c.commodity_code.is_unique
