"""Phase 1-2: profile raw data, clean records, build daily/weekly panels and event panels.

Usage:  .venv/bin/python scripts/run_pipeline.py
Reads data/raw/*.csv (never modified). Writes data/interim, data/processed, results/profiling.
No outcome regression is run here.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from did_analysis import cleaning, panel, profiling  # noqa: E402
from did_analysis.config import get_event, load_config, resolve  # noqa: E402


def main() -> None:
    cfg = load_config()
    raw_dir, interim, processed = resolve(cfg, "raw_dir"), resolve(cfg, "interim_dir"), resolve(cfg, "processed_dir")
    prof_dir = resolve(cfg, "results_dir") / "profiling"
    tab_dir = resolve(cfg, "results_dir") / "tables"
    for d in (interim, processed, prof_dir, tab_dir):
        d.mkdir(parents=True, exist_ok=True)

    aliases = pd.read_csv(resolve(cfg, "market_aliases"), dtype=str, keep_default_na=False)
    commodities = pd.read_csv(resolve(cfg, "commodities"))
    commodities["comparison_eligible"] = commodities["comparison_eligible"].astype(bool)

    print("Loading raw files ...")
    raw = cleaning.load_raw(raw_dir, cfg["raw_files"])
    parsed = cleaning.parse_fields(raw, cfg["cleaning"]["date_format"])

    # ---------------- profiling of the raw data
    print("Profiling ...")
    profiling.raw_file_summary(parsed).to_csv(prof_dir / "raw_file_summary.csv", index=False)
    profiling.monthly_rows(parsed).to_csv(prof_dir / "monthly_rows_by_district.csv", index=False)
    profiling.april_2024_gap(parsed).to_csv(prof_dir / "april_2024_gap.csv", index=False)
    profiling.daily_rows_window(parsed, "2024-03-01", "2024-05-31").to_csv(prof_dir / "daily_rows_mar_may_2024.csv", index=False)
    profiling.alias_overlap_checks(parsed, aliases).to_csv(prof_dir / "alias_overlap_checks.csv", index=False)
    profiling.grade_by_month(parsed).to_csv(prof_dir / "grade_labels_by_month.csv", index=False)
    profiling.commodity_spellings(parsed).to_csv(prof_dir / "commodity_spellings.csv", index=False)

    # ---------------- cleaning
    print("Cleaning ...")
    valid, flagged, audit = cleaning.clean_records(raw, aliases, commodities, cfg["cleaning"])
    audit.to_csv(prof_dir / "cleaning_audit.csv", index=False)
    profiling.flag_summary(flagged).to_csv(prof_dir / "price_flag_summary.csv", index=False)
    flagged[flagged["flag_outlier"] | flagged["flag_implausible_low"] | flagged["flag_modal_outside_range"] | flagged["flag_min_gt_max"]][
        ["source_file", "source_row", "district", "market", "commodity", "variety", "grade", "date",
         "min_price", "max_price", "modal_price", "flag_outlier", "flag_implausible_low",
         "flag_modal_outside_range", "flag_min_gt_max"]
    ].to_csv(prof_dir / "flagged_price_records.csv", index=False)
    valid.to_parquet(interim / "records_clean.parquet", index=False)

    # missing values per raw column (empty strings count as missing)
    miss = (raw[cleaning.RAW_COLUMNS].apply(lambda s: s.str.strip().eq("")).sum()).rename("empty_values")
    miss.to_frame().to_csv(prof_dir / "missing_values_raw.csv")

    # ---------------- panels
    print("Building panels ...")
    daily = panel.daily_prices(valid)
    daily.to_csv(processed / "daily_prices.csv.gz", index=False)
    weekly = panel.weekly_panel(daily)
    weekly.to_csv(processed / "weekly_panel.csv.gz", index=False)
    profiling.panel_coverage(weekly, "2024-01-01", "2026-10-26").to_csv(prof_dir / "weekly_coverage_by_commodity_district.csv", index=False)

    treated = cfg["panel"]["treated_commodity_code"]
    for key in ("primary", "secondary", "placebo_year"):
        ev = get_event(cfg, key)
        ep, cov = panel.build_event_panel(
            weekly, commodities, ev, treated,
            min_cov=cfg["panel"]["min_unit_week_coverage"],
            min_units=cfg["panel"]["min_units_per_commodity"],
            districts=cfg["analysis_districts"],
        )
        ep.to_csv(processed / f"event_panel_{ev.name}.csv.gz", index=False)
        cov.to_csv(tab_dir / f"unit_coverage_{ev.name}.csv", index=False)
        summ = (ep[ep.period != "anticipation"].groupby(["commodity", "treated"])
                .agg(units=("unit_id", "nunique"), markets=("market_id", "nunique"), unit_weeks=("unit_id", "size"))
                .reset_index().sort_values(["treated", "units"], ascending=False))
        summ.to_csv(tab_dir / f"sample_composition_{ev.name}.csv", index=False)
        print(f"  {ev.name}: {ep.unit_id.nunique()} units, {ep.commodity.nunique()} commodities, "
              f"{ep[ep.treated==1].unit_id.nunique()} treated units, {len(ep)} unit-weeks")
    print("Done.")


if __name__ == "__main__":
    main()
