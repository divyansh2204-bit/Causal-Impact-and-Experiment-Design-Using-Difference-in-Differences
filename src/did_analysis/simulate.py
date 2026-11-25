"""Simulated commodity x market x week panels with a KNOWN treatment effect.

These data are synthetic. They exist only to check that the estimators recover known
effects and that the inference procedures have the right size. Nothing produced from them
is a real policy effect.

Data-generating process (log price):

    y_cmt = a_cm + g_mt + h_ct + tau_t * Onion_c * Post_t + delta * Onion_c * t + e_cmt
    e_cmt = rho * e_cm,t-1 + v_cmt

* a_cm  unit effects; g_mt market x week shocks (common to all commodities in a market);
* h_ct  AR(1) commodity x week shocks common to all markets of a commodity. These make a
  single treated commodity hard: unit-clustered SEs ignore them and over-reject.
* tau_t treatment effect (constant ``tau`` or a dynamic path), delta a differential trend.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def simulate_panel(n_markets: int = 30, n_controls: int = 20, n_pre: int = 26, n_post: int = 26,
                   tau: float = 0.10, rho: float = 0.6, sd_unit: float = 0.4, sd_mw: float = 0.05,
                   sd_ct: float = 0.04, rho_ct: float = 0.7, sd_e: float = 0.08, missing_rate: float = 0.1,
                   pretrend: float = 0.0, dynamic: np.ndarray | None = None,
                   anticipation_weeks: int = 0, seed: int = 0) -> pd.DataFrame:
    """Return a panel with the same columns as the real event panels.

    ``dynamic`` (length n_post) overrides ``tau`` with a per-post-week effect.
    """
    rng = np.random.default_rng(seed)
    n_comm = n_controls + 1
    weeks = pd.date_range("2030-01-07", periods=n_pre + anticipation_weeks + n_post, freq="W-MON")
    T = len(weeks)
    event_idx = n_pre + anticipation_weeks
    et = np.arange(T) - event_idx
    a = rng.normal(7.5, sd_unit, size=(n_comm, n_markets))
    g = rng.normal(0, sd_mw, size=(n_markets, T))
    h = np.zeros((n_comm, T))  # persistent commodity x week shocks (AR(1))
    h[:, 0] = rng.normal(0, sd_ct / np.sqrt(1 - rho_ct ** 2), size=n_comm)
    for t in range(1, T):
        h[:, t] = rho_ct * h[:, t - 1] + rng.normal(0, sd_ct, size=n_comm)
    e = np.zeros((n_comm, n_markets, T))
    e[:, :, 0] = rng.normal(0, sd_e / np.sqrt(1 - rho ** 2), size=(n_comm, n_markets))
    for t in range(1, T):
        e[:, :, t] = rho * e[:, :, t - 1] + rng.normal(0, sd_e, size=(n_comm, n_markets))
    eff = np.zeros(T)
    post_mask = et >= 0
    eff[post_mask] = dynamic if dynamic is not None else tau
    y = a[:, :, None] + g[None, :, :] + h[:, None, :] + e
    y[0] += eff[None, :] + pretrend * et[None, :]
    c_idx, m_idx, t_idx = np.meshgrid(np.arange(n_comm), np.arange(n_markets), np.arange(T), indexing="ij")
    df = pd.DataFrame({
        "commodity_code": c_idx.ravel() + 100, "market_n": m_idx.ravel(), "t": t_idx.ravel(), "log_price": y.ravel(),
    })
    df.loc[df.commodity_code == 100, "commodity_code"] = 23  # treated commodity takes the onion code
    df["commodity"] = np.where(df.commodity_code == 23, "SIM_treated", "SIM_control_" + df.commodity_code.astype(str))
    df["district"] = np.where(df.market_n < n_markets // 2, "SIM_A", "SIM_B")
    df["market"] = "SIM_market_" + df.market_n.astype(str)
    df["market_id"] = df["district"] + "|" + df["market"]
    df["unit_id"] = df.commodity_code.astype(str) + "|" + df.market_id
    df["week"] = weeks[df.t.values]
    df["week_id"] = df.week.dt.strftime("%Y-%m-%d")
    df["market_week"] = df.market_id + "|" + df.week_id
    df["event_time"] = et[df.t.values]
    df["period"] = np.select([df.event_time < -anticipation_weeks, df.event_time < 0], ["pre", "anticipation"], "post")
    df["treated"] = (df.commodity_code == 23).astype(int)
    df["post"] = (df.period == "post").astype(int)
    df["treat_post"] = df.treated * df.post
    df["price"] = np.exp(df.log_price)
    df["simulated"] = True
    keep = rng.random(len(df)) >= missing_rate
    return df.loc[keep].drop(columns=["market_n", "t"]).reset_index(drop=True)
