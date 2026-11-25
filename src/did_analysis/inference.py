"""Inference for designs with one (or few) treated clusters.

* ``placebo_commodity_ri`` - randomisation / permutation inference that reassigns treatment
  to each comparison commodity (Fisher-style, in the spirit of Conley & Taber 2011), with a
  test-inversion confidence set.
* ``placebo_dates``        - in-time placebo event dates inside the pre-period.
* ``wild_cluster_bootstrap`` - wild cluster *restricted* (null-imposed) bootstrap-t with
  Rademacher or Webb weights (Cameron, Gelbach & Miller 2008; MacKinnon & Webb 2017).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .estimators import Absorber, fe_ols, validate_inputs

WEBB = np.array([-np.sqrt(1.5), -1.0, -np.sqrt(0.5), np.sqrt(0.5), 1.0, np.sqrt(1.5)])


# --------------------------------------------------------------------------- helpers
def _cluster_se_single(d_res: np.ndarray, u: np.ndarray, codes: np.ndarray, n_groups: int,
                       factor: float) -> np.ndarray:
    """Cluster-robust SE of a single-regressor FWL coefficient; vectorised over columns.

    ``d_res`` (N,) or (N,J); ``u`` (N,J) residuals. Returns (J,) standard errors.
    """
    if d_res.ndim == 1:
        d_res = d_res[:, None]
    if u.ndim == 1:
        u = u[:, None]
    score = d_res * u
    s = np.zeros((n_groups, score.shape[1]))
    np.add.at(s, codes, score)
    meat = (s ** 2).sum(axis=0)
    bread = (d_res ** 2).sum(axis=0)
    return np.sqrt(factor * meat / bread ** 2)


# --------------------------------------------------------------------------- placebo commodities
def ri_confidence_sets(b: float, placebo_estimates: np.ndarray,
                       alphas: tuple[float, ...] = (0.10, 0.05)) -> dict[float, tuple[float, float]]:
    """Invert the placebo RI test: accept b0 iff p(b0) = (1 + c(b0)) / (J + 1) > alpha,
    with c(b0) = #{j : |b_j| >= |b - b0|}.

    Acceptance needs c >= m, m = floor(alpha (J+1) - 1) + 1, i.e. |b - b0| <= the m-th
    largest |b_j|. If m <= 0 every b0 is accepted (interval is unbounded); if m > J none is.
    """
    abs_sorted = np.sort(np.abs(np.asarray(placebo_estimates, float)))[::-1]
    J = len(abs_sorted)
    out = {}
    for a in alphas:
        m = int(np.floor(a * (J + 1) - 1)) + 1
        if m <= 0:
            out[a] = (-np.inf, np.inf)
        elif m > J:
            out[a] = (np.nan, np.nan)
        else:
            q = abs_sorted[m - 1]
            out[a] = (b - q, b + q)
    return out


def _treated_group(panel: pd.DataFrame, treated_col: str, group_col: str):
    g = panel.loc[panel[treated_col] == 1, group_col].unique()
    if len(g) != 1:
        raise ValueError(f"expected exactly one treated group, found {len(g)}")
    return g[0]


def _pre_volatility(panel: pd.DataFrame, fe: list[str], y: str, group_col: str, post_col: str) -> dict:
    """SD over pre-period weeks of each commodity's mean FE-residualised outcome.

    Measures how much a commodity's price moves relative to its markets in ordinary weeks;
    used to standardise placebo statistics (one treated group may be more volatile)."""
    yr = Absorber(panel, fe).residualise(panel[y].to_numpy(float))
    d = pd.DataFrame({"g": panel[group_col].values, "w": panel["week_id"].values, "r": yr, "post": panel[post_col].values})
    wk = d[d.post == 0].groupby(["g", "w"])["r"].mean()
    return wk.groupby(level="g").std().to_dict()


def placebo_commodity_ri(panel: pd.DataFrame, fe: list[str], y: str = "log_price",
                         cluster: str = "unit_id", treated_col: str = "treated",
                         post_col: str = "post", group_col: str = "commodity_code",
                         alphas: tuple[float, ...] = (0.10, 0.05)) -> dict:
    """Placebo-commodity randomisation inference for the DiD coefficient.

    The actual estimate uses the full panel. Each placebo estimate drops the treated
    commodity and pretends comparison commodity ``j`` was treated at the same date.
    Two-sided p = (1 + #{|b_j| >= |b|}) / (J + 1); the same is reported for |t|.
    Confidence sets by test inversion: {b0 : p(b0) > alpha}, which here equals
    b +/- the appropriate order statistic of |b_j| (placebo draws do not depend on b0).
    """
    validate_inputs(panel, y, [treated_col, post_col], fe, [cluster, group_col])
    d = (panel[treated_col] * panel[post_col]).astype(float)
    actual = fe_ols(panel.assign(_d=d), y, ["_d"], fe=fe, cluster=cluster)
    b, t = float(actual.params["_d"]), float(actual.tvalues["_d"])

    ctrl = panel[panel[treated_col] == 0].reset_index(drop=True)
    groups = sorted(ctrl[group_col].unique())
    D = np.column_stack([(ctrl[group_col] == g).to_numpy(float) * ctrl[post_col].to_numpy(float) for g in groups])
    ab = Absorber(ctrl, fe)
    Yr = ab.residualise(ctrl[y].to_numpy(float))
    Dr = ab.residualise(D)
    bj = (Dr * Yr[:, None]).sum(0) / (Dr ** 2).sum(0)
    U = Yr[:, None] - Dr * bj
    codes, uniq = pd.factorize(ctrl[cluster])
    n, g = len(ctrl), len(uniq)
    nested = sum(lv - 1 for c, lv in zip(fe, ab.levels)
                 if (ctrl.groupby(c)[cluster].nunique() <= 1).all())
    factor = g / (g - 1) * (n - 1) / max(n - 1 - (ab.dof - nested), 1)
    sej = _cluster_se_single(Dr, U, codes, g, factor)
    tj = bj / sej
    J = len(groups)
    p_b = (1 + np.sum(np.abs(bj) >= abs(b))) / (J + 1)
    p_t = (1 + np.sum(np.abs(tj) >= abs(t))) / (J + 1)
    # volatility-standardised statistic: b / SD of the commodity's pre-period weekly mean residual
    vol_actual = _pre_volatility(panel, fe, y, group_col, post_col).get(_treated_group(panel, treated_col, group_col), np.nan)
    vol_ctrl = _pre_volatility(ctrl, fe, y, group_col, post_col)
    sj = bj / np.array([vol_ctrl[g] for g in groups])
    s_act = b / vol_actual
    p_s = (1 + np.sum(np.abs(sj) >= abs(s_act))) / (J + 1)
    cis = ri_confidence_sets(b, bj, alphas)
    placebo = pd.DataFrame({group_col: groups, "estimate": bj, "se_cluster": sej, "t": tj,
                            "pre_volatility": [vol_ctrl[g] for g in groups], "standardised": sj})
    return {
        "estimate": b, "t": t, "se_cluster": float(actual.bse["_d"]), "pre_volatility": float(vol_actual),
        "standardised": float(s_act), "p_value_standardised": float(p_s),
        "n_placebos": J, "p_value_coef": float(p_b), "p_value_t": float(p_t),
        "min_attainable_p": 1 / (J + 1), "ci": cis, "placebos": placebo,
    }


# --------------------------------------------------------------------------- placebo dates
def placebo_dates(pre_panel: pd.DataFrame, fe: list[str], fake_event_times: list[int],
                  y: str = "log_price", cluster: str = "unit_id") -> pd.DataFrame:
    """Re-estimate with fake event times using pre-period data only.

    ``pre_panel`` must contain only pre-period observations; D = Treated x 1[event_time >= k].
    """
    rows = []
    for k in fake_event_times:
        fake_post = (pre_panel["event_time"] >= k).astype(int)
        if fake_post.nunique() < 2:
            continue
        p = pre_panel.assign(_d=pre_panel["treated"] * fake_post)
        r = fe_ols(p, y, ["_d"], fe=fe, cluster=cluster)
        rows.append({"fake_event_time": k, "estimate": float(r.params["_d"]), "se_cluster": float(r.bse["_d"]),
                     "p_cluster": float(r.pvalues["_d"]), "weeks_before": int((pre_panel.event_time < k).groupby(pre_panel.week_id).first().sum()),
                     "weeks_after": int((pre_panel.event_time >= k).groupby(pre_panel.week_id).first().sum())})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- wild cluster bootstrap
def wild_cluster_bootstrap(df: pd.DataFrame, y: str, d: str, fe: list[str], cluster: str,
                           other_x: list[str] | None = None, B: int = 999, weights: str = "webb",
                           seed: int = 0, null: float = 0.0, chunk: int = 250) -> dict:
    """Wild cluster restricted bootstrap-t for H0: coef(d) = ``null``.

    The null is imposed when generating bootstrap samples (WCR), which MacKinnon & Webb show
    performs far better than the unrestricted version with few clusters. Bootstrap outcomes
    are re-residualised on all fixed effects for every draw (exact, not approximated).
    Returns the bootstrap p-value (symmetric, |t*| >= |t|) and the draws.
    """
    other_x = other_x or []
    validate_inputs(df, y, [d, *other_x], fe, [cluster])
    rng = np.random.default_rng(seed)
    ab = Absorber(df, fe)
    Yr = ab.residualise(df[y].to_numpy(float) - null * df[d].to_numpy(float))
    Dr = ab.residualise(df[d].to_numpy(float))
    Xo = ab.residualise(df[other_x].to_numpy(float)) if other_x else np.zeros((len(df), 0))
    if Xo.ndim == 1:
        Xo = Xo[:, None]
    Z = np.column_stack([Dr, Xo])
    ztz_inv = np.linalg.inv(Z.T @ Z)
    codes, uniq = pd.factorize(df[cluster])
    G, n, k = len(uniq), len(df), Z.shape[1]

    def tstat(yres: np.ndarray) -> np.ndarray:
        """t-statistics for column(s) of residualised outcomes; cluster-robust, coef 0."""
        if yres.ndim == 1:
            yres = yres[:, None]
        coefs = ztz_inv @ (Z.T @ yres)            # (k, m)
        u = yres - Z @ coefs                      # (N, m)
        out = np.empty(yres.shape[1])
        for j in range(yres.shape[1]):
            sc = Z * u[:, [j]]
            s = np.zeros((G, k))
            np.add.at(s, codes, sc)
            v = ztz_inv @ (s.T @ s) @ ztz_inv
            out[j] = coefs[0, j] / np.sqrt(max(v[0, 0], 1e-300))
        return out, coefs[0]

    t_obs, b_obs = tstat(Yr)
    # restricted model (coef on d fixed at null): residualised y on other_x only
    if Xo.shape[1]:
        gam = np.linalg.lstsq(Xo, Yr, rcond=None)[0]
        fit_r = Xo @ gam
    else:
        fit_r = np.zeros(n)
    u_r = Yr - fit_r
    t_star, b_star = [], []
    for start in range(0, B, chunk):
        m = min(chunk, B - start)
        if weights == "webb":
            v = rng.choice(WEBB, size=(G, m))
        elif weights == "rademacher":
            v = rng.choice([-1.0, 1.0], size=(G, m))
        else:
            raise ValueError("weights must be 'webb' or 'rademacher'")
        ystar = fit_r[:, None] + ab.residualise(u_r[:, None] * v[codes])
        ts, bs = tstat(ystar)
        t_star.append(ts)
        b_star.append(bs)
    t_star = np.concatenate(t_star)
    p = float(np.mean(np.abs(t_star) >= abs(t_obs[0])))
    return {"t": float(t_obs[0]), "estimate": float(b_obs[0]) + null, "p_value": p, "B": B,
            "n_clusters": G, "weights": weights, "t_star": t_star}
