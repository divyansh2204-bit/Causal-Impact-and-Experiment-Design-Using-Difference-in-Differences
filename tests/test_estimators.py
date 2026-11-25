import numpy as np
import pandas as pd
import pytest
from linearmodels.iv.absorbing import AbsorbingLS

from did_analysis.estimators import (Absorber, RegressionInputError, did_2x2, did_means_table,
                                     estimate_did, fe_ols, validate_inputs)


def test_validation_rejects_missing_columns(sim_panel):
    with pytest.raises(RegressionInputError, match="missing columns"):
        fe_ols(sim_panel, "log_price", ["nope"], fe=["unit_id"])


def test_validation_rejects_missing_values(sim_panel):
    bad = sim_panel.copy()
    bad.loc[0, "log_price"] = np.nan
    with pytest.raises(RegressionInputError, match="missing values"):
        fe_ols(bad, "log_price", ["treat_post"], fe=["unit_id"])


def test_validation_rejects_constant_and_collinear(sim_panel):
    with pytest.raises(RegressionInputError, match="constant"):
        validate_inputs(sim_panel.assign(c=1.0), "log_price", ["c"])
    # Treated is absorbed by unit FE -> collinear
    with pytest.raises(RegressionInputError, match="collinear"):
        fe_ols(sim_panel, "log_price", ["treated"], fe=["unit_id"])


def test_validation_rejects_empty_and_infinite(sim_panel):
    with pytest.raises(RegressionInputError, match="empty"):
        fe_ols(sim_panel.iloc[:0], "log_price", ["treat_post"])
    bad = sim_panel.copy()
    bad.loc[0, "log_price"] = np.inf
    with pytest.raises(RegressionInputError, match="non-finite"):
        fe_ols(bad, "log_price", ["treat_post"], fe=["unit_id"])


def test_absorber_residuals_orthogonal_to_all_fe(sim_panel):
    ab = Absorber(sim_panel, ["unit_id", "market_week"])
    r = ab.residualise(sim_panel["log_price"].to_numpy())
    for c in ["unit_id", "market_week"]:
        assert np.abs(pd.Series(r).groupby(sim_panel[c].values).mean()).max() < 1e-8


def test_2x2_coefficient_equals_difference_of_means(sim_panel):
    res = did_2x2(sim_panel)
    tab = did_means_table(sim_panel)
    assert res.params["treated:post"] == pytest.approx(tab.attrs["did"], abs=1e-10)
    mine = estimate_did(sim_panel, "pooled_2x2", cluster="unit_id")
    assert mine.params["treat_post"] == pytest.approx(res.params["treated:post"], abs=1e-10)
    # same small-sample cluster correction as statsmodels
    assert mine.bse["treat_post"] == pytest.approx(res.bse["treated:post"], rel=1e-6)


@pytest.mark.parametrize("fe", [["unit_id", "week_id"], ["unit_id", "market_week"]])
def test_fe_ols_matches_linearmodels(sim_panel, fe):
    mine = fe_ols(sim_panel, "log_price", ["treat_post"], fe=fe, cluster="unit_id")
    cats = pd.DataFrame({c: pd.Categorical(sim_panel[c]) for c in fe})
    lm = AbsorbingLS(sim_panel["log_price"], sim_panel[["treat_post"]].astype(float), absorb=cats).fit(
        cov_type="clustered", clusters=pd.factorize(sim_panel["unit_id"])[0])
    assert mine.params["treat_post"] == pytest.approx(lm.params["treat_post"], abs=1e-8)
    # SEs agree up to the degrees-of-freedom convention for absorbed effects
    assert mine.bse["treat_post"] == pytest.approx(lm.std_errors["treat_post"], rel=0.05)


def test_twoway_cluster_runs_and_is_psd(sim_panel):
    r = fe_ols(sim_panel, "log_price", ["treat_post"], fe=["unit_id", "market_week"], cluster=["unit_id", "week_id"])
    assert r.bse["treat_post"] > 0
    assert r.n_clusters["unit_id"] == sim_panel.unit_id.nunique()


def test_wald_test_shapes(sim_panel):
    p = sim_panel.assign(x2=sim_panel["treat_post"] * (sim_panel["event_time"] > 10))
    r = fe_ols(p, "log_price", ["treat_post", "x2"], fe=["unit_id", "market_week"], cluster="unit_id")
    w = r.wald(["treat_post", "x2"])
    assert w["df_num"] == 2 and 0 <= w["p_value"] <= 1
