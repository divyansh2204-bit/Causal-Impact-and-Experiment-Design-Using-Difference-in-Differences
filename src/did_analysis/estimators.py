"""Difference-in-Differences estimators.

* ``did_2x2``  - pooled OLS  Y = a + b1 T + b2 Post + b3 T*Post  (statsmodels).
* ``fe_ols``   - OLS with any number of absorbed fixed effects (alternating projections /
  Frisch-Waugh-Lovell), with IID, one-way and two-way cluster-robust variances. Used for
  TWFE, market x week FE specifications and event studies. Point estimates are cross-checked
  against ``linearmodels.AbsorbingLS`` in the tests.

Regression inputs are validated (missing values, constant regressors, missing columns) so a
broken panel fails loudly instead of returning a number.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
import scipy.sparse as sp
import statsmodels.formula.api as smf
from scipy import stats


# --------------------------------------------------------------------------- validation
class RegressionInputError(ValueError):
    """Raised when a regression input is invalid."""


def validate_inputs(df: pd.DataFrame, y: str, x: list[str], fe: list[str] | None = None,
                    cluster: list[str] | None = None) -> None:
    cols = [y, *x, *(fe or []), *(cluster or [])]
    missing = [c for c in cols if c not in df.columns]
    if missing:
        raise RegressionInputError(f"missing columns: {missing}")
    if len(df) == 0:
        raise RegressionInputError("empty estimation sample")
    na = df[cols].isna().sum()
    if na.any():
        raise RegressionInputError(f"missing values in regression inputs: {na[na > 0].to_dict()}")
    if not np.isfinite(df[[y, *x]].to_numpy(dtype=float)).all():
        raise RegressionInputError("non-finite values in outcome/regressors")
    for c in x:
        if df[c].nunique() < 2:
            raise RegressionInputError(f"regressor {c!r} is constant in the sample")


# --------------------------------------------------------------------------- demeaning
class Absorber:
    """Residualise columns on several sets of fixed effects by alternating projections.

    Supports 1-D and 2-D arrays (columns are residualised jointly), so bootstrap and placebo
    draws can be processed as one matrix.
    """

    def __init__(self, df: pd.DataFrame, fe: list[str], tol: float = 1e-10, maxiter: int = 10_000):
        self.n = len(df)
        self.tol, self.maxiter = tol, maxiter
        self.mats, self.counts, self.levels = [], [], []
        for c in fe:
            codes, uniq = pd.factorize(df[c], sort=False)
            m = sp.csr_matrix((np.ones(self.n), (np.arange(self.n), codes)), shape=(self.n, len(uniq)))
            self.mats.append(m)
            self.counts.append(np.asarray(m.sum(axis=0)).ravel())
            self.levels.append(len(uniq))
        self.fe = fe

    def residualise(self, a: np.ndarray) -> np.ndarray:
        x = np.array(a, dtype=float, copy=True)
        one_d = x.ndim == 1
        if one_d:
            x = x[:, None]
        if not self.mats:
            return x.ravel() if one_d else x
        scale = np.maximum(np.abs(x).max(axis=0), 1e-300)
        for it in range(self.maxiter):
            delta = 0.0
            for m, cnt in zip(self.mats, self.counts):
                means = (m.T @ x) / cnt[:, None]
                adj = m @ means
                x -= adj
                delta = max(delta, float(np.max(np.abs(adj).max(axis=0) / scale)))
            if delta < self.tol or len(self.mats) == 1:
                break
        else:  # pragma: no cover
            raise RuntimeError("alternating projections did not converge")
        return x.ravel() if one_d else x

    @property
    def dof(self) -> int:
        """Approximate number of absorbed parameters (sum of levels minus redundancies)."""
        return int(sum(self.levels) - max(len(self.levels) - 1, 0))


# --------------------------------------------------------------------------- variance
def _cluster_meat(xu: np.ndarray, groups: np.ndarray) -> tuple[np.ndarray, int]:
    codes, uniq = pd.factorize(groups)
    g = len(uniq)
    s = np.zeros((g, xu.shape[1]))
    np.add.at(s, codes, xu)
    return s.T @ s, g


def _nested(fe_col: pd.Series, cl: pd.Series) -> bool:
    return bool((pd.DataFrame({"f": fe_col.values, "c": cl.values}).groupby("f")["c"].nunique() <= 1).all())


@dataclass
class FEResult:
    params: pd.Series
    cov: pd.DataFrame
    nobs: int
    cov_type: str
    n_clusters: dict = field(default_factory=dict)
    absorbed_dof: int = 0
    resid: np.ndarray | None = None
    df_resid_inference: float = np.inf

    @property
    def bse(self) -> pd.Series:
        return pd.Series(np.sqrt(np.clip(np.diag(self.cov.values), 0, None)), index=self.params.index)

    @property
    def tvalues(self) -> pd.Series:
        return self.params / self.bse

    @property
    def pvalues(self) -> pd.Series:
        d = self.df_resid_inference
        dist = stats.t(d) if np.isfinite(d) else stats.norm
        return pd.Series(2 * dist.sf(np.abs(self.tvalues)), index=self.params.index)

    def conf_int(self, alpha: float = 0.05) -> pd.DataFrame:
        d = self.df_resid_inference
        q = (stats.t(d) if np.isfinite(d) else stats.norm).ppf(1 - alpha / 2)
        return pd.DataFrame({"lower": self.params - q * self.bse, "upper": self.params + q * self.bse})

    def wald(self, names: list[str]) -> dict:
        """Joint Wald test that ``names`` are all zero; F with (q, G-1) df when clustered."""
        b = self.params[names].values
        v = self.cov.loc[names, names].values
        w = float(b @ np.linalg.pinv(v) @ b)
        q = len(names)
        d2 = self.df_resid_inference
        if np.isfinite(d2):
            p = float(stats.f.sf(w / q, q, d2))
        else:
            p = float(stats.chi2.sf(w, q))
        return {"wald": w, "F": w / q, "df_num": q, "df_den": d2, "p_value": p}


def fe_ols(df: pd.DataFrame, y: str, x: list[str], fe: list[str] | None = None,
           cluster: str | list[str] | None = None, absorber: Absorber | None = None,
           keep_resid: bool = False) -> FEResult:
    """OLS of ``y`` on ``x`` absorbing ``fe``; cluster-robust if ``cluster`` given.

    ``cluster`` may be one column (one-way) or two columns (Cameron-Gelbach-Miller two-way).
    Small-sample factor: G/(G-1) * (N-1)/(N-K), where K counts regressors plus absorbed
    effects not nested within the cluster variable (the reghdfe convention). Inference uses
    t(G-1) for clustered variances, t(N-K) for IID.
    """
    fe = fe or []
    clusters = [cluster] if isinstance(cluster, str) else list(cluster or [])
    validate_inputs(df, y, x, fe, clusters)
    ab = absorber or Absorber(df, fe)
    Y = ab.residualise(df[y].to_numpy(float))
    X = ab.residualise(df[x].to_numpy(float))
    if X.ndim == 1:
        X = X[:, None]
    xtx = X.T @ X
    if np.linalg.matrix_rank(xtx) < X.shape[1]:
        raise RegressionInputError("regressors are collinear with the fixed effects")
    xtx_inv = np.linalg.inv(xtx)
    beta = xtx_inv @ (X.T @ Y)
    u = Y - X @ beta
    n, k = X.shape
    names = list(x)

    if not clusters:
        dof_fe = ab.dof if fe else 1  # constant absorbed or explicit
        df_r = n - k - dof_fe
        s2 = float(u @ u) / df_r
        cov = s2 * xtx_inv
        res = FEResult(pd.Series(beta, names), pd.DataFrame(cov, names, names), n, "iid",
                       absorbed_dof=ab.dof, df_resid_inference=df_r)
    else:
        xu = X * u[:, None]
        covs, gs = [], {}

        def one(cl_vals: np.ndarray, label: str) -> np.ndarray:
            meat, g = _cluster_meat(xu, cl_vals)
            gs[label] = g
            nested = sum(lv - 1 for c, lv in zip(fe, ab.levels) if _nested(df[c], pd.Series(cl_vals)))
            kk = k + (ab.dof - nested if fe else 1)
            c = g / (g - 1) * (n - 1) / max(n - kk, 1)
            return c * xtx_inv @ meat @ xtx_inv

        if len(clusters) == 1:
            cov = one(df[clusters[0]].to_numpy(), clusters[0])
            g_min = gs[clusters[0]]
        elif len(clusters) == 2:
            a, b = clusters
            inter = (df[a].astype(str) + "§" + df[b].astype(str)).to_numpy()
            cov = one(df[a].to_numpy(), a) + one(df[b].to_numpy(), b) - one(inter, f"{a}x{b}")
            w, vecs = np.linalg.eigh(cov)
            if (w < 0).any():  # Cameron-Gelbach-Miller PSD fix
                cov = vecs @ np.diag(np.clip(w, 0, None)) @ vecs.T
            g_min = min(gs[a], gs[b])
        else:
            raise ValueError("at most two-way clustering is supported")
        res = FEResult(pd.Series(beta, names), pd.DataFrame(cov, names, names), n,
                       "cluster:" + "+".join(clusters), n_clusters=gs, absorbed_dof=ab.dof,
                       df_resid_inference=g_min - 1)
    if keep_resid:
        res.resid = u
    return res


# --------------------------------------------------------------------------- 2x2 DiD
def did_2x2(df: pd.DataFrame, y: str = "log_price", treated: str = "treated", post: str = "post",
            cluster: str | None = "unit_id"):
    """Basic DiD: Y = a + b1*Treated + b2*Post + b3*Treated*Post + e (statsmodels OLS).

    Returns the fitted statsmodels results; b3 is the coefficient ``treated:post``.
    """
    validate_inputs(df, y, [treated, post], cluster=[cluster] if cluster else None)
    model = smf.ols(f"{y} ~ {treated} * {post}", data=df)
    if cluster:
        codes = pd.factorize(df[cluster])[0]
        return model.fit(cov_type="cluster", cov_kwds={"groups": codes})
    return model.fit()


def did_means_table(df: pd.DataFrame, y: str = "log_price") -> pd.DataFrame:
    """Four-cell table of mean outcomes and the implied difference-in-differences."""
    m = df.groupby(["treated", "post"])[y].mean().unstack()
    m.index = m.index.map({0: "comparison", 1: "treated"})
    m.columns = m.columns.map({0: "pre", 1: "post"})
    m["post_minus_pre"] = m["post"] - m["pre"]
    did = m.loc["treated", "post_minus_pre"] - m.loc["comparison", "post_minus_pre"]
    m.loc["treated_minus_comparison"] = m.loc["treated"] - m.loc["comparison"]
    m.attrs["did"] = did
    return m


# --------------------------------------------------------------------------- specifications
SPECS = {
    "pooled_2x2": [],
    "twfe_unit_week": ["unit_id", "week_id"],
    "unit_marketweek": ["unit_id", "market_week"],
}


def estimate_did(df: pd.DataFrame, spec: str = "unit_marketweek", y: str = "log_price",
                 d: str = "treat_post", cluster: str | list[str] | None = "unit_id") -> FEResult:
    """Estimate one of the pre-registered DiD specifications with ``fe_ols``.

    ``pooled_2x2`` includes Treated and Post explicitly (no absorbed effects).
    """
    if spec == "pooled_2x2":
        # Treated and Post enter explicitly; the constant is absorbed as a single-level FE.
        return fe_ols(df.assign(_all=0), y, ["treated", "post", d], fe=["_all"], cluster=cluster)
    return fe_ols(df, y, [d], fe=SPECS[spec], cluster=cluster)
