"""Tests for the Streamlit dashboard (dashboard/).

Run in the dashboard environment (dashboard/requirements.txt + pytest):
    ~/.venvs/did-dashboard/bin/python -m pytest -q tests/test_dashboard.py

They prove that every live number equals the committed published result, that every page
renders, and that the app writes nothing into the repository. They need only committed
files (no data/raw), so they also pass in a fresh clone.
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import hashlib  # noqa: E402
import json  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pytest  # noqa: E402

pytest.importorskip("streamlit")
pytest.importorskip("plotly")

ROOT = Path(__file__).resolve().parents[1]
DASH = ROOT / "dashboard"
sys.path.insert(0, str(DASH))

import compute as C  # noqa: E402
import data as D  # noqa: E402

TOL = 1e-8
SUMMARY = json.loads((ROOT / "results" / "summary.json").read_text())
TABLES = ROOT / "results" / "tables"
MAIN_FE_LABEL = list(C.FE_CHOICES)[0]


def saved(name: str) -> pd.DataFrame:
    return pd.read_csv(TABLES / f"{name}.csv")


def assert_frame_close(live: pd.DataFrame, ref: pd.DataFrame, cols: list[str]) -> None:
    assert len(live) == len(ref)
    np.testing.assert_allclose(live[cols].to_numpy(float), ref[cols].to_numpy(float), rtol=0, atol=TOL, equal_nan=True)


def all_comparison_codes() -> tuple[int, ...]:
    s = C.main_sample("primary")
    return tuple(sorted(int(c) for c in s[s.treated == 0].commodity_code.unique()))


DISTRICTS = tuple(D.config()["analysis_districts"])


# --------------------------------------------------------------------------- (a) main estimate
def test_main_estimate_equals_summary():
    live, pub = C.baseline("primary")["main"], SUMMARY["primary_main"]
    for k in ("estimate", "pct", "se_unit", "p_unit"):
        assert live[k] == pytest.approx(pub[k], abs=TOL), k
    assert live["nobs"] == pub["nobs"]


def test_identifying_sample_equals_summary():
    live, pub = C.baseline("primary")["ident"], SUMMARY["primary_sample"]
    for k in ("onion_units_total", "onion_units_identifying_with_market_week_fe", "markets_with_onion_and_controls",
              "onion_only_markets", "comparison_units", "comparison_commodities"):
        assert live[k] == pub[k], k
    b = C.baseline("primary")
    assert (b["nobs"], b["weeks_pre"], b["weeks_post"]) == (pub["nobs_main"], pub["weeks_pre"], pub["weeks_post"])


# --------------------------------------------------------------------------- (b) randomisation inference
def test_ri_equals_summary():
    live, pub = C.ri("primary")["summary"], SUMMARY["primary_ri"]
    for k in ("estimate", "t", "se_cluster", "pre_volatility", "standardised", "p_value_standardised",
              "p_value_coef", "p_value_t", "min_attainable_p"):
        assert live[k] == pytest.approx(pub[k], abs=TOL), k
    assert live["n_placebos"] == pub["n_placebos"]
    np.testing.assert_allclose(live["ci95"], pub["ci95"], atol=TOL)
    np.testing.assert_allclose(live["ci90"], pub["ci90"], atol=TOL)


def test_placebo_commodities_equal_table():
    live = C.ri("primary")["placebos"].sort_values("estimate").reset_index(drop=True)
    assert_frame_close(live, saved("primary_placebo_commodities"), ["commodity_code", "estimate", "se_cluster", "t",
                                                                     "pre_volatility", "standardised"])


def test_clustering_variants_equal_table():
    live = C.clustering_live()
    ref = saved("primary_inference_comparison").iloc[: len(live)]
    assert list(live.method) == list(ref.method)
    assert_frame_close(live, ref, ["estimate", "se", "p_value", "ci95_lower", "ci95_upper"])
    assert list(live.n_clusters) == list(ref.n_clusters.fillna("").astype(str))


# --------------------------------------------------------------------------- (c) 2x2 and specifications
def test_did_means_equal_table():
    b = C.baseline("primary")
    ref = saved("primary_did_means")
    assert list(b["means"].index) == list(ref.treated)
    assert_frame_close(b["means"].reset_index(drop=True), ref, ["pre", "post", "post_minus_pre"])


def test_three_specifications_equal_table():
    live, ref = C.baseline("primary")["regressions"], saved("primary_regressions")
    assert list(live.spec) == list(ref.spec) and list(live.term) == list(ref.term)
    assert_frame_close(live, ref, ["coef", "se_unit_cluster", "p_unit_cluster", "nobs", "pct_effect"])
    specs = SUMMARY["primary_specs"]
    tp = live[live.term == "treated:post"].reset_index(drop=True)
    for i, s in enumerate(specs):
        assert tp.coef[i] == pytest.approx(s["coef"], abs=TOL)


# --------------------------------------------------------------------------- (d) event study, pre-trends, placebo dates
def test_binned_event_study_equals_table():
    live = C.event_study("primary")["table"]
    ref = saved("primary_event_study")
    assert list(live.bin) == list(ref.bin) and list(live.kind) == list(ref.kind)
    assert_frame_close(live, ref, ["mid", "coef", "se", "lower", "upper", "p_ri_bin"])


def test_weekly_event_study_equals_table():
    assert_frame_close(C.event_study("primary")["weekly"], saved("primary_event_study_weekly"),
                       ["event_time", "coef", "se", "lower", "upper"])


def test_pretrend_p_values_equal_summary():
    live, pub = C.event_study("primary")["pretest"], SUMMARY["primary_pretrend"]
    for k in ("wald", "F", "p_value", "p_ri", "df_num", "df_den"):
        assert live[k] == pytest.approx(pub[k], abs=TOL), k
    assert live["bins"] == pub["bins"] and live["n_placebos"] == pub["n_placebos"]
    assert_frame_close(C.event_study("primary")["placebo_walds"], saved("primary_pretrend_placebo_walds"),
                       ["commodity_code", "wald", "p_cluster"])


def test_placebo_dates_equal_table():
    live, ref = C.placebo_dates(), saved("primary_placebo_dates")
    assert list(live.fake_week) == list(ref.fake_week)
    assert_frame_close(live, ref, ["fake_event_time", "estimate", "se_cluster", "p_cluster", "weeks_before", "weeks_after"])


# --------------------------------------------------------------------------- (e) placebo year
def test_placebo_year_comparison_equals_table():
    live, ref = C.placebo_year_comparison(), saved("event_study_2025_vs_2026")
    assert list(live.year) == list(ref.year) and list(live.bin) == list(ref.bin)
    assert_frame_close(live, ref, ["mid", "coef", "se", "lower", "upper", "p_ri_bin"])


def test_placebo_year_estimates_equal_summary():
    live, pub = C.ri("placebo_year")["summary"], SUMMARY["placebo_year"]
    assert live["estimate"] == pytest.approx(pub["estimate"], abs=TOL)
    assert live["p_value_coef"] == pytest.approx(pub["p_ri"], abs=TOL)
    np.testing.assert_allclose(live["ci95"], pub["ci95"], atol=TOL)
    pre = C.event_study("placebo_year")["pretest"]
    assert pre["p_ri"] == pytest.approx(pub["pretrend"]["p_ri"], abs=TOL)
    assert pre["p_value"] == pytest.approx(pub["pretrend"]["p_value"], abs=TOL)


# --------------------------------------------------------------------------- secondary event (shown live on page 7)
def test_secondary_event_equals_saved():
    pub = SUMMARY["secondary"]
    assert C.baseline("secondary")["main"]["estimate"] == pytest.approx(pub["main"]["coef"], abs=TOL)
    r = C.ri("secondary")["summary"]
    assert r["p_value_coef"] == pytest.approx(pub["ri"]["p_value_coef"], abs=TOL)
    np.testing.assert_allclose(r["ci95"], pub["ri"]["ci95"], atol=TOL)
    es = C.event_study("secondary")
    assert es["pretest"]["p_ri"] == pytest.approx(pub["pretrend"]["p_ri"], abs=TOL)
    assert_frame_close(es["table"], saved("secondary_event_study"), ["coef", "se", "lower", "upper", "p_ri_bin"])
    assert_frame_close(C.baseline("secondary")["regressions"], saved("secondary_regressions"),
                       ["coef", "se_unit_cluster", "p_unit_cluster"])


# --------------------------------------------------------------------------- (f) sensitivity explorer
def test_sensitivity_defaults_equal_published():
    res = C.sensitivity(all_comparison_codes(), DISTRICTS, 26, MAIN_FE_LABEL)
    assert res["warnings"] == []
    assert res["estimate"] == pytest.approx(SUMMARY["primary_main"]["estimate"], abs=TOL)
    assert res["se_unit"] == pytest.approx(SUMMARY["primary_main"]["se_unit"], abs=TOL)
    assert res["nobs"] == SUMMARY["primary_main"]["nobs"]
    assert res["p_ri"] == pytest.approx(SUMMARY["primary_ri"]["p_value_coef"], abs=TOL)
    np.testing.assert_allclose(res["ri_ci95"], SUMMARY["primary_ri"]["ci95"], atol=TOL)
    assert res["identifying_onion_units"] == SUMMARY["primary_sample"]["onion_units_identifying_with_market_week_fe"]
    assert res["min_attainable_p"] == pytest.approx(SUMMARY["primary_ri"]["min_attainable_p"], abs=TOL)


def test_sensitivity_twfe_equals_r11():
    res = C.sensitivity(all_comparison_codes(), DISTRICTS, 26, "TWFE: unit + week FE")
    r11 = saved("robustness_summary").set_index("label").loc["R11 TWFE unit + week FE"]
    assert res["estimate"] == pytest.approx(r11.estimate, abs=TOL)
    assert res["se_unit"] == pytest.approx(r11.se_unit, abs=TOL)
    assert res["p_ri"] == pytest.approx(r11.p_ri, abs=TOL)


@pytest.mark.parametrize("row", saved("robustness_leave_one_commodity_out").to_dict("records"),
                         ids=lambda r: r["dropped"])
def test_sensitivity_leave_one_out_reproduces_table(row):
    inv = {v: k for k, v in D.commodity_names().items()}
    codes = tuple(c for c in all_comparison_codes() if c != inv[row["dropped"]])
    res = C.sensitivity(codes, DISTRICTS, 26, MAIN_FE_LABEL)
    assert res["estimate"] == pytest.approx(row["estimate"], abs=TOL)
    assert res["se_unit"] == pytest.approx(row["se_unit"], abs=TOL)


@pytest.mark.parametrize("district", ["Nashik", "Kolar"])
def test_sensitivity_district_exclusion_matches_r5(district):
    """Excluding one district from the committed panel reproduces R5a / R5b."""
    res = C.sensitivity(all_comparison_codes(), tuple(d for d in DISTRICTS if d != district), 26, MAIN_FE_LABEL)
    row = saved("robustness_summary").set_index("label").loc[f"R5{'a' if district == 'Nashik' else 'b'} exclude {district}"]
    assert res["estimate"] == pytest.approx(row.estimate, abs=TOL)
    assert res["p_ri"] == pytest.approx(row.p_ri, abs=TOL)


def test_sensitivity_guard_few_placebos():
    codes = all_comparison_codes()[:3]
    res = C.sensitivity(codes, DISTRICTS, 26, MAIN_FE_LABEL)
    assert "p_ri" not in res and any("placebo" in w for w in res["warnings"])
    assert res["min_attainable_p"] == pytest.approx(1 / (res["comparison_commodities"] + 1))


def test_sensitivity_guard_no_identifying_units():
    """A vegetable x district selection in which no market reports both onion and the vegetable."""
    s = C.main_sample("primary")
    for d in DISTRICTS:
        sd = s[s.district == d]
        onion_mkts = set(sd[sd.treated == 1].market_id)
        for g in all_comparison_codes():
            veg_mkts = set(sd[sd.commodity_code == g].market_id)
            if veg_mkts and not veg_mkts & onion_mkts:
                res = C.sensitivity((g,), (d,), 26, MAIN_FE_LABEL)
                assert res["identifying_onion_units"] == 0
                assert "estimate" not in res and "p_ri" not in res
                assert any("not identified" in w for w in res["warnings"])
                return
    pytest.skip("no selection without identifying onion units exists in the committed panel")


# --------------------------------------------------------------------------- (g) every page renders
import app  # noqa: E402

PAGE_FUNCS = [fn.__name__ for fn, *_ in app.PAGES]


def _page_script(fn_name: str) -> str:
    return (f"import sys\nsys.dont_write_bytecode = True\nsys.path.insert(0, {str(DASH)!r})\n"
            f"import app\napp.{fn_name}()\n")


@pytest.mark.parametrize("fn_name", PAGE_FUNCS)
def test_page_renders_without_exception(fn_name):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_string(_page_script(fn_name), default_timeout=180).run()
    assert not at.exception, [e.value for e in at.exception]
    assert len(at.title) == 1


def test_full_app_entry_point_renders():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(DASH / "app.py"), default_timeout=180).run()
    assert not at.exception, [e.value for e in at.exception]
    assert at.title[0].value.startswith("Causal Impact")


def test_widget_interactions_render():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_string(_page_script("page_prices"), default_timeout=180).run()
    at.radio(key="px_scale").set_value("Index (= 100 at primary pre-period start)").run()
    at.toggle(key="px_per_market").set_value(True).run()
    assert not at.exception
    at = AppTest.from_string(_page_script("page_sensitivity"), default_timeout=180).run()
    assert any("equals the published" in s.value for s in at.success)
    at.slider(key="sx_post").set_value(10).run()
    at.radio(key="sx_fe").set_value("TWFE: unit + week FE").run()
    assert not at.exception


# --------------------------------------------------------------------------- (h) the app writes no files
def _snapshot() -> dict[str, str]:
    out = {}
    for p in ROOT.rglob("*"):
        rel = p.relative_to(ROOT)
        if rel.parts[0] in {".git", ".venv"} or not p.is_file():
            continue
        out[str(rel)] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def _git_status() -> str:
    try:
        return subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"], cwd=ROOT, text=True,
                              capture_output=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return ""


def test_app_writes_no_files():
    from streamlit.testing.v1 import AppTest
    before, status_before = _snapshot(), _git_status()
    AppTest.from_file(str(DASH / "app.py"), default_timeout=180).run()
    for fn_name in PAGE_FUNCS:
        AppTest.from_string(_page_script(fn_name), default_timeout=180).run()
    assert _snapshot() == before
    assert _git_status() == status_before


# --------------------------------------------------------------------------- provenance and packaging
def test_bangladesh_dates_come_from_readme():
    readme = (ROOT / "README.md").read_text()
    assert D.BANGLADESH_TEXT in readme
    assert D.BANGLADESH_START.strftime("%-d %b") == "2 Mar" and D.BANGLADESH_END_APPROX.strftime("%-d %b") == "17 Aug"


def test_dashboard_requirements_are_minimal_and_pinned():
    lines = [ln.strip() for ln in (DASH / "requirements.txt").read_text().splitlines() if ln.strip()]
    names = {ln.split("==")[0].lower() for ln in lines}
    assert all("==" in ln for ln in lines)
    assert {"streamlit", "plotly", "pandas", "numpy", "scipy", "statsmodels", "pyyaml"} == names
    assert not names & {"jupyter", "nbconvert", "ipykernel", "linearmodels", "matplotlib", "seaborn", "pyarrow", "pytest"}


def test_dashboard_does_not_import_plotting():
    for f in ("app.py", "compute.py", "data.py"):
        assert "plotting" not in (DASH / f).read_text()
