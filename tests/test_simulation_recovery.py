"""Estimator behaviour on simulated data with KNOWN effects (synthetic data only)."""
import numpy as np
import pandas as pd
import pytest

from did_analysis.estimators import estimate_did
from did_analysis.event_study import estimate_event_study
from did_analysis.inference import (placebo_commodity_ri, placebo_dates, ri_confidence_sets,
                                    wild_cluster_bootstrap)
from did_analysis.simulate import simulate_panel

FE = ["unit_id", "market_week"]


def _drop_antic(df):
    return df[df.period != "anticipation"].reset_index(drop=True)


@pytest.mark.parametrize("tau", [0.0, 0.10, -0.15])
def test_unbiased_recovery_of_known_effect(tau):
    est = [estimate_did(simulate_panel(tau=tau, seed=s), "unit_marketweek").params["treat_post"] for s in range(40)]
    # mean over replications close to the truth; MC s.e. ~ sd/sqrt(40)
    assert np.mean(est) == pytest.approx(tau, abs=3 * np.std(est) / np.sqrt(40) + 0.005)


def test_all_specifications_recover_effect_without_market_shocks():
    df = simulate_panel(tau=0.2, seed=3, sd_ct=0.0, sd_mw=0.0, missing_rate=0.0)
    for spec in ["pooled_2x2", "twfe_unit_week", "unit_marketweek"]:
        assert estimate_did(df, spec).params["treat_post"] == pytest.approx(0.2, abs=0.02)


def test_event_study_recovers_dynamic_path_and_flat_pretrends():
    path = np.r_[np.zeros(4), np.full(8, 0.1), np.full(14, 0.2)]
    est = []
    for s in range(15):
        df = simulate_panel(dynamic=path, seed=100 + s, anticipation_weeks=2, sd_ct=0.01)
        tab, _, _ = estimate_event_study(df, FE)
        est.append(tab.set_index("bin")["coef"])
    m = pd.concat(est, axis=1).mean(axis=1)
    assert abs(m["[0,3]"]) < 0.03
    assert m["[8,11]"] == pytest.approx(0.1, abs=0.03)
    assert m["[16,19]"] == pytest.approx(0.2, abs=0.03)
    for b in ["[-28,-23]", "[-22,-19]", "[-10,-7]"]:
        assert abs(m[b]) < 0.03


def test_event_study_detects_a_built_in_pretrend():
    df = simulate_panel(tau=0.0, pretrend=0.01, seed=5, anticipation_weeks=2, sd_ct=0.005)
    tab, _, pre = estimate_event_study(df, FE)
    assert pre["p_value"] < 0.01
    assert tab.set_index("bin").loc["[-28,-23]", "coef"] < -0.15


def test_ri_confidence_set_matches_brute_force_inversion():
    rng = np.random.default_rng(0)
    bj = rng.normal(0, 0.1, size=22)
    b = 0.17
    cis = ri_confidence_sets(b, bj, (0.10, 0.05))
    grid = np.linspace(-1, 1, 20001)
    for a, (lo, hi) in cis.items():
        p = (1 + (np.abs(bj)[None, :] >= np.abs(b - grid)[:, None]).sum(1)) / 23
        acc = grid[p > a]
        assert acc.min() == pytest.approx(lo, abs=2e-4) and acc.max() == pytest.approx(hi, abs=2e-4)
    assert ri_confidence_sets(b, bj[:5], (0.05,))[0.05] == (-np.inf, np.inf)  # J+1=6: p >= 1/6 > 0.05


def test_placebo_ri_has_correct_size_while_unit_clustering_overrejects():
    """Under tau = 0 with commodity-level shocks, unit-clustered tests over-reject;
    placebo-commodity RI rejects at about its nominal rate."""
    rej_ri, rej_cl = [], []
    for s in range(60):
        df = simulate_panel(tau=0.0, seed=1000 + s, n_controls=19, sd_ct=0.04)
        ri = placebo_commodity_ri(df, FE)
        rej_ri.append(ri["p_value_coef"] <= 0.10)
        r = estimate_did(df, "unit_marketweek", cluster="unit_id")
        rej_cl.append(r.pvalues["treat_post"] <= 0.10)
    assert np.mean(rej_ri) <= 0.20
    assert np.mean(rej_cl) >= 0.35


def test_placebo_ri_has_power_against_large_effect():
    p = [placebo_commodity_ri(simulate_panel(tau=0.4, seed=s, sd_ct=0.04), FE)["p_value_coef"] for s in range(10)]
    assert np.mean(np.array(p) <= 0.10) >= 0.9
    cover = []
    for s in range(30):
        r = placebo_commodity_ri(simulate_panel(tau=0.4, seed=500 + s, sd_ct=0.04), FE)
        lo, hi = r["ci"][0.05]
        cover.append(lo < 0.4 < hi)
    assert r["n_placebos"] == 20
    assert np.mean(cover) >= 0.85  # nominal 95% under exchangeable commodity shocks


def test_placebo_dates_center_on_zero_under_no_pretrend():
    df = simulate_panel(tau=0.3, seed=9, sd_ct=0.01)
    pre = df[df.period == "pre"].reset_index(drop=True)
    pdx = placebo_dates(pre, FE, list(range(-20, -9)))
    assert len(pdx) == 11
    assert abs(pdx["estimate"].mean()) < 0.05  # far from the true post effect 0.3


def test_wild_cluster_bootstrap_valid_pvalues():
    df = simulate_panel(tau=0.0, seed=21, sd_ct=0.0)
    w = wild_cluster_bootstrap(df, "log_price", "treat_post", FE, "market_id", B=199, seed=1)
    assert 0 <= w["p_value"] <= 1 and w["n_clusters"] == 30
    df1 = simulate_panel(tau=0.2, seed=21, sd_ct=0.0)
    w1 = wild_cluster_bootstrap(df1, "log_price", "treat_post", FE, "market_id", B=199, seed=1)
    assert w1["p_value"] < 0.01
    # imposing the true value as the null should not reject
    w2 = wild_cluster_bootstrap(df1, "log_price", "treat_post", FE, "market_id", B=199, seed=1,
                                null=w1["estimate"])
    assert w2["p_value"] > 0.5
