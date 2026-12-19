"""Streamlit dashboard for the Agmarknet onion export-policy difference-in-differences project.

Run locally from the repository root:   streamlit run dashboard/app.py

Every number shown is either computed live by the project's own functions (src/did_analysis)
on the committed panels in data/processed, or read from a committed results file. Wording
follows README.md and docs/RESULTS_INTERPRETATION.md. The app never writes files.
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True  # keep the repository free of __pycache__ written by the app

from pathlib import Path  # noqa: E402

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402

import compute as C  # noqa: E402
import data as D  # noqa: E402

BLUE = "#2a78d6"
ORANGE = "#d97706"
GREY = "#8a8f98"
DARK = "#1f2933"
BAND = "rgba(138,143,152,0.22)"
SHADE = "rgba(217,119,6,0.10)"


# =========================================================================== formatting helpers
def f_lp(b: float) -> str:
    """Log points with sign."""
    return f"{b:+.3f}".replace("-", "−")


def f_pct(x: float) -> str:
    return f"{x:+.1f}%".replace("-", "−")


def f_p(p: float) -> str:
    if p is None or not np.isfinite(p):
        return "—"
    return f"{p:.1e}" if p < 0.001 else f"{p:.3f}"


def f_date(ts) -> str:
    return pd.Timestamp(ts).strftime("%-d %b %Y")


def f_set_pct(lo: float, hi: float) -> str:
    return f"[{f_pct(C.pct(lo))}, {f_pct(C.pct(hi))}]"


def join_and(items) -> str:
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def source(text: str) -> None:
    st.caption(f"Source: {text}")


def crosscheck(live: pd.DataFrame, saved: pd.DataFrame, cols: list[str], saved_name: str) -> None:
    """Show the largest absolute difference between a live table and the committed one."""
    try:
        diff = float(np.nanmax(np.abs(live[cols].to_numpy(float) - saved[cols].to_numpy(float))))
    except Exception:  # shape mismatch
        st.warning(f"Live result could not be aligned with `{saved_name}`.")
        return
    ok = diff < 1e-8
    msg = f"Cross-check against `{saved_name}`: largest absolute difference {diff:.1e}."
    (st.success if ok else st.warning)(msg, icon="✅" if ok else "⚠️")


# =========================================================================== shared chart pieces
def events_for_markers() -> list[tuple[str, pd.Timestamp, str]]:
    """(label, date, colour) for event markers; every date comes from configs/config.yaml."""
    pr, sec, py = D.event("primary"), D.event("secondary"), D.event("placebo_year")
    return [
        ("Secondary: duty cut", sec.effective_date, GREY),
        ("Primary: announcement", pr.announcement_date, ORANGE),
        ("Primary: duty withdrawn", pr.effective_date, BLUE),
        ("Placebo year (no duty change)", py.effective_date, GREY),
    ]


def add_event_markers(fig: go.Figure) -> None:
    fig.add_vrect(x0=D.BANGLADESH_START, x1=D.BANGLADESH_END_APPROX, fillcolor=SHADE, line_width=0, layer="below")
    fig.add_annotation(x=D.BANGLADESH_START, y=1.0, yref="paper", xanchor="left", yanchor="bottom", showarrow=False,
                       text=f"Bangladesh import stop ({D.BANGLADESH_TEXT})", font=dict(size=11, color=ORANGE))
    for i, (label, date, col) in enumerate(events_for_markers()):
        fig.add_vline(x=date, line=dict(color=col, dash="dash", width=1.5))
        fig.add_annotation(x=date, y=0.02 + 0.07 * (i % 2), yref="paper", text=label, showarrow=False,
                           xanchor="left", font=dict(size=10, color=col), bgcolor="rgba(255,255,255,0.75)")


def es_figure(tab: pd.DataFrame, band: pd.DataFrame | None, title: str, x_title: str) -> go.Figure:
    """Binned event study: coefficients with 95% CIs, placebo band, reference and anticipation bins marked."""
    fig = go.Figure()
    if band is not None:
        b = band.sort_values("mid")
        fig.add_trace(go.Scatter(x=list(b["mid"]) + list(b["mid"][::-1]), y=list(b["hi"]) + list(b["lo"][::-1]),
                                 fill="toself", fillcolor=BAND, line=dict(width=0), hoverinfo="skip",
                                 name="Placebo commodities, 5th–95th percentile"))
    styles = {"pre": ("Pre-period bins", GREY, "circle"), "reference": ("Reference bin (normalised to 0)", DARK, "diamond"),
              "anticipation": ("Announcement / anticipation weeks", ORANGE, "square"), "post": ("Post-period bins", BLUE, "circle")}
    for kind, (name, col, sym) in styles.items():
        t = tab[tab.kind == kind]
        if t.empty:
            continue
        p_ri = t["p_ri_bin"].map(f_p) if "p_ri_bin" in t else pd.Series("—", index=t.index)
        fig.add_trace(go.Scatter(
            x=t["mid"], y=t["coef"], mode="markers", name=name,
            marker=dict(color=col, size=11 if kind == "reference" else 9, symbol=sym),
            error_y=dict(type="data", symmetric=False, array=t["upper"] - t["coef"], arrayminus=t["coef"] - t["lower"],
                         color=col, thickness=1.4, width=4),
            customdata=np.column_stack([t["bin"], t["lower"], t["upper"], p_ri]),
            hovertemplate="Bin %{customdata[0]}<br>Estimate %{y:.3f}<br>95% CI [%{customdata[1]:.3f}, "
                          "%{customdata[2]:.3f}]<br>RI p for the bin: %{customdata[3]}<extra></extra>"))
    fig.add_hline(y=0, line=dict(color=GREY, width=1))
    fig.add_vline(x=-0.5, line=dict(color=BLUE, dash="dot", width=1))
    fig.update_layout(title=title, xaxis_title=x_title, yaxis_title="Estimate (log points)", height=470,
                      legend=dict(orientation="h", yanchor="top", y=-0.18), margin=dict(t=60))
    return fig


def headline() -> dict:
    """The published main specification, computed live."""
    b = C.baseline("primary")
    r = C.ri("primary")["summary"]
    return {**b["main"], "ident": b["ident"], "ri": r, "weeks_pre": b["weeks_pre"], "weeks_post": b["weeks_post"]}


# =========================================================================== page 1: overview
def page_overview() -> None:
    cfg = D.config()
    pr, sec = D.event("primary"), D.event("secondary")
    h = headline()
    ri = h["ri"]
    sec_ri = C.ri("secondary")["summary"]
    sec_pre = C.event_study("secondary")["pretest"]

    st.title("Causal Impact and Experiment Design Using Difference-in-Differences")
    st.markdown(
        f"**Did India's onion export-policy changes move wholesale onion prices?** A pre-registered "
        f"difference-in-differences (DiD) evaluation on Agmarknet daily mandi prices for "
        f"{join_and(cfg['analysis_districts'])}, 2024–2026.")

    st.subheader("Headline result (computed live)")
    st.markdown(
        f"Primary event: {pr.description}. Over the {h['weeks_post']} weeks after the withdrawal, onion wholesale "
        f"prices moved **{f_pct(h['pct'])} relative to {h['ident']['comparison_commodities']} comparison vegetables "
        f"in the same markets and weeks** ({f_lp(h['estimate'])} log points).")
    c = st.columns(4)
    c[0].metric("DiD estimate (log points)", f_lp(h["estimate"]), border=True,
                help="Main specification: unit + market×week fixed effects, log price.")
    c[1].metric("Relative change", f_pct(h["pct"]), border=True, help="100·(e^β − 1)")
    c[2].metric("Randomisation-inference p", f_p(ri["p_value_coef"]), border=True,
                help=f"Placebo-commodity RI with J = {ri['n_placebos']} placebos; the smallest attainable p is "
                     f"1/(J+1) = {f_p(ri['min_attainable_p'])}.")
    c[3].metric("95% RI confidence set", f_set_pct(*ri["ci95"]), border=True,
                help=f"In log points: [{f_lp(ri['ci95'][0])}, {f_lp(ri['ci95'][1])}]")
    c = st.columns(4)
    c[0].metric("Observations (unit-weeks)", f"{h['nobs']:,}", border=True)
    c[1].metric("Onion units (commodity × market)", h["ident"]["onion_units_total"], border=True,
                help=f"{h['ident']['onion_units_identifying_with_market_week_fe']} of them are in markets that also "
                     f"report vegetables and identify the main estimate.")
    c[2].metric("Comparison commodities", h["ident"]["comparison_commodities"], border=True)
    c[3].metric("Comparison units", h["ident"]["comparison_units"], border=True)
    if ri["p_value_coef"] <= ri["min_attainable_p"] + 1e-12:
        st.caption("The RI p-value equals the minimum attainable with this number of placebo commodities.")

    st.warning(
        f"**An association with the policy period, not the effect of the duty.** Removing an export duty should "
        f"*raise* domestic prices. The fall coincides with Bangladesh stopping imports of Indian onion "
        f"({D.BANGLADESH_TEXT}) and with heavy rabi arrivals, so the duty's own effect is not identified. "
        f"The secondary event ({f_date(sec.effective_date)} duty cut) shows no reliable evidence: RI p = "
        f"{f_p(sec_ri['p_value_coef'])}, and its pre-trends fail (RI pre-trend p = {f_p(sec_pre['p_ri'])}).",
        icon="⚠️")

    st.subheader("Policy timeline")
    st.plotly_chart(timeline_figure())
    source("event dates from `configs/config.yaml`; Bangladesh import-stop period from `README.md`.")

    st.subheader("How to read this dashboard")
    st.markdown("""
| Page | What it shows | Live or saved |
|---|---|---|
| Price explorer | Weekly prices from the committed panel | **Live** |
| DiD estimate | 2×2 means and the three pre-registered specifications | **Live** |
| Event study | Binned and weekly event studies, pre-trend tests, 2026 placebo year | **Live** (computed once, then cached) |
| Inference | Placebo-commodity RI, placebo dates, clustering variants | **Live**; wild bootstrap and Monte Carlo are **saved** |
| Robustness | Pre-registered robustness checks | **Saved** (`results/tables`) |
| Other designs | Secondary event (live) and Nashik triple difference (saved) | Mixed |
| Sensitivity explorer | Your own sample variations | **Live, exploration only** |

"Live" means the project's own functions in `src/did_analysis` run on the committed panels in
`data/processed`, with the published arguments; each live table is cross-checked against the
committed result. "Saved" means the number is read from a committed results file, either because it
needs the raw data (not in the repository) or because it is too slow to re-run on a free server.
""")


def timeline_figure() -> go.Figure:
    pr, sec, py = D.event("primary"), D.event("secondary"), D.event("placebo_year")
    fig = go.Figure()
    rows = [
        ("Secondary event", sec.pre_start, sec.event_week, sec.post_end, GREY),
        ("Primary event", pr.pre_start, pr.event_week, pr.post_end, BLUE),
        ("Placebo year", py.pre_start, py.event_week, py.post_end, GREY),
    ]
    for i, (name, a, e, z, col) in enumerate(rows):
        y = len(rows) - i
        fig.add_trace(go.Scatter(x=[a, e], y=[y, y], mode="lines", line=dict(color=col, width=10), opacity=0.35,
                                 name=f"{name}: pre-period", showlegend=False,
                                 hovertemplate=f"{name} pre-period<br>{f_date(a)} – week before announcement<extra></extra>"))
        fig.add_trace(go.Scatter(x=[e, z], y=[y, y], mode="lines", line=dict(color=col, width=10), opacity=0.8,
                                 name=f"{name}: post-period", showlegend=False,
                                 hovertemplate=f"{name} post-period<br>week of {f_date(e)} – {f_date(z)}<extra></extra>"))
    pts = [
        (sec.effective_date, 3, f"{f_date(sec.effective_date)}: {sec.description}", GREY),
        (pr.announcement_date, 2, f"{f_date(pr.announcement_date)}: withdrawal announced", ORANGE),
        (pr.effective_date, 2, f"{f_date(pr.effective_date)}: {pr.description}", BLUE),
        (py.effective_date, 1, f"{f_date(py.effective_date)}: {py.description}", GREY),
    ]
    for x, y, text, col in pts:
        fig.add_trace(go.Scatter(x=[x], y=[y], mode="markers", marker=dict(size=13, color=col, line=dict(color="white", width=1.5)),
                                 showlegend=False, hovertemplate=text + "<extra></extra>"))
    fig.add_vrect(x0=D.BANGLADESH_START, x1=D.BANGLADESH_END_APPROX, fillcolor=SHADE, line_width=0, layer="below")
    fig.add_annotation(x=D.BANGLADESH_START, y=3.5, text=f"Bangladesh import stop ({D.BANGLADESH_TEXT})", showarrow=False,
                       xanchor="left", font=dict(size=11, color=ORANGE))
    fig.update_yaxes(tickvals=[3, 2, 1], ticktext=["Secondary (duty cut)", "Primary (duty withdrawn)", "Placebo year"],
                     range=[0.4, 3.8])
    fig.update_layout(height=280, margin=dict(t=20, b=30, l=10, r=10), hovermode="closest")
    return fig


# =========================================================================== page 2: price explorer
def page_prices() -> None:
    cfg = D.config()
    st.title("Price explorer")
    st.caption("Live, from `data/processed/weekly_panel.csv.gz` (analysis districts only). Descriptive; no estimation.")
    districts_all = list(cfg["analysis_districts"])
    for name, why in cfg.get("excluded_districts", {}).items():
        st.caption(f"{name} is excluded from the analysis: {why}")

    w = D.weekly_panel()
    w = w[w.district.isin(districts_all)]
    onion_code = int(cfg["panel"]["treated_commodity_code"])
    onion_name = D.commodity_names()[onion_code]
    comparison = sorted(C.main_sample("primary").query("treated == 0").commodity.unique())

    c1, c2 = st.columns(2)
    districts = c1.multiselect("Districts", districts_all, default=districts_all, key="px_districts")
    mkts_avail = sorted(w[w.district.isin(districts)].market.unique())
    markets = c2.multiselect("Markets (empty = all markets in the selected districts)", mkts_avail, key="px_markets")
    veg_default = [v for v in ("Potato", "Tomato") if v in comparison]
    vegs = st.multiselect(f"Comparison vegetables ({onion_name} is always shown)", comparison, default=veg_default,
                          key="px_vegs", help="The comparison vegetables of the primary design.")
    c1, c2 = st.columns([2, 1])
    scale = c1.radio("Scale", ["Price (Rs/quintal)", "Log price", "Index (= 100 at primary pre-period start)"],
                     horizontal=True, key="px_scale")
    per_market = c2.toggle("One line per market", value=False, key="px_per_market")

    if not districts:
        st.info("Select at least one district.")
        return
    sel = w[w.district.isin(districts) & w.commodity.isin([onion_name, *vegs])]
    if markets:
        sel = sel[sel.market.isin(markets)]
    if sel.empty:
        st.info("No reports for this selection.")
        return

    keys = ["commodity", "district", "market"] if per_market else ["commodity"]
    if per_market:
        series = sel[keys + ["week", "price"]].copy()
    else:
        series = sel.groupby(["commodity", "week"], as_index=False)["price"].median()
    weeks = pd.date_range(sel.week.min(), sel.week.max(), freq="W-MON")
    base_week = D.event("primary").pre_start
    fig = go.Figure()
    n_series = 0
    for k, g in series.groupby(keys):
        k = k if isinstance(k, tuple) else (k,)
        y = g.set_index("week")["price"].reindex(weeks)  # missing weeks stay missing (shown as gaps)
        if scale.startswith("Log"):
            y = np.log(y)
        elif scale.startswith("Index"):
            after = y[y.index >= base_week].dropna()
            if after.empty:
                continue
            y = 100 * y / after.iloc[0]
        is_onion = k[0] == onion_name
        label = " · ".join(str(x) for x in k)
        fig.add_trace(go.Scatter(x=weeks, y=y, mode="lines", name=label, connectgaps=False,
                                 line=dict(width=3 if is_onion else 1.6, color=BLUE if (is_onion and not per_market) else None)))
        n_series += 1
    add_event_markers(fig)
    ytitle = {"P": "Rs/quintal", "L": "log(Rs/quintal)", "I": "Index (= 100 at pre-period start)"}[scale[0]]
    fig.update_layout(height=520, yaxis_title=ytitle, hovermode="x unified",
                      legend=dict(orientation="h", yanchor="top", y=-0.12), margin=dict(t=40))
    st.plotly_chart(fig)
    agg = "one line per commodity × market" if per_market else \
        "for each commodity, the weekly median across the selected markets"
    st.caption(
        f"{n_series} series; {agg}. The unit of the project is the commodity × market × week median of the daily "
        f"modal price. **Weeks with no reports are absent (not imputed), as in the project**, and appear as gaps. "
        f"Index: each series divided by its first observed value on or after {f_date(base_week)} (the primary "
        f"pre-period start). Event dates from `configs/config.yaml`; Bangladesh period from `README.md`.")


# =========================================================================== page 3: DiD estimate
def page_did() -> None:
    b = C.baseline("primary")
    pr = D.event("primary")
    st.title("Difference-in-differences estimate")
    st.caption("Live: `analysis.main_sample` and `analysis.baseline_tables` on "
               "`data/processed/event_panel_duty_withdrawal_2025.csv.gz`.")
    st.markdown(
        f"Sample: {b['weeks_pre']} pre weeks ({f_date(pr.pre_start)}–{f_date(pr.pre_end)}) and "
        f"{b['weeks_post']} post weeks (week of {f_date(pr.event_week)}–{f_date(pr.post_end)}). The announcement "
        f"weeks are excluded from the main estimate. Outcome: log of the weekly median modal price (Rs/quintal) for "
        f"each commodity × market. {b['nobs']:,} unit-weeks.")

    st.subheader("The 2×2 table of mean log prices")
    m = b["means"].rename(index={"comparison": "Comparison vegetables", "treated": "Onion",
                                 "treated_minus_comparison": "Onion − vegetables"},
                          columns={"pre": "Pre", "post": "Post", "post_minus_pre": "Post − pre"})
    st.dataframe(m.style.format("{:.4f}"))
    on, veg = b["means"].loc["treated", "post_minus_pre"], b["means"].loc["comparison", "post_minus_pre"]
    st.markdown(
        f"Onion's mean log price changed by {f_lp(on)} from pre to post; the vegetables' by {f_lp(veg)}. The "
        f"difference of these changes, **{f_lp(b['means_did'])}**, is β₃ of the pooled 2×2 model. β₃ measures how "
        f"much more onion fell than the comparison group. Read as a causal effect, it would be the policy-induced "
        f"change *only if* onion would otherwise have moved like the vegetables, which the project argues is doubtful.")
    crosscheck(b["means"].reset_index(drop=True), D.table("primary_did_means"), ["pre", "post", "post_minus_pre"],
               "results/tables/primary_did_means.csv")

    st.subheader("The three pre-registered specifications")
    reg = b["regressions"]
    main = reg[reg.term == "treated:post"][["spec", "coef", "pct_effect", "se_unit_cluster", "p_unit_cluster", "nobs",
                                            "fixed_effects"]]
    st.dataframe(main.rename(columns={"spec": "Specification", "coef": "β (log points)", "pct_effect": "% effect",
                                      "se_unit_cluster": "SE (unit-clustered)", "p_unit_cluster": "p (unit-clustered)",
                                      "nobs": "Obs.", "fixed_effects": "Fixed effects"}),
                 hide_index=True, column_config={"β (log points)": st.column_config.NumberColumn(format="%.4f"),
                                                 "% effect": st.column_config.NumberColumn(format="%.1f%%"),
                                                 "SE (unit-clustered)": st.column_config.NumberColumn(format="%.4f"),
                                                 "p (unit-clustered)": st.column_config.NumberColumn(format="%.2e")})
    with st.expander("All coefficients of the pooled 2×2 model"):
        st.dataframe(reg[reg.spec.str.startswith("(1)")][["term", "coef", "se_unit_cluster", "p_unit_cluster"]],
                     hide_index=True)
    crosscheck(reg, D.table("primary_regressions"), ["coef", "se_unit_cluster", "p_unit_cluster"],
               "results/tables/primary_regressions.csv")
    st.markdown("""
- **(1) Pooled 2×2 OLS.** log price = a + b₁·Onion + b₂·Post + b₃·Onion×Post. It compares four averages and uses no fixed effects.
- **(2) Two-way fixed effects (TWFE): unit + week.** Each commodity × market unit gets its own level, and each week its own common shock shared by all units.
- **(3) MAIN: unit + market×week.** Each market in each week gets its own shock, so onion is compared only with vegetables sold *in the same market in the same week*. Shocks common to all commodities in a market-week cancel out.

Unit-clustered standard errors are shown for transparency. With one treated commodity they understate uncertainty; the **Inference** page explains why the project relies on placebo-commodity randomisation inference instead. A log-point coefficient β corresponds to a percentage effect of 100·(e^β − 1).
""")

    st.subheader("Who identifies the main estimate?")
    idt = b["ident"]
    twfe = reg[reg.spec.str.startswith("(2)")].iloc[0]
    st.markdown(
        f"With market×week fixed effects, an onion unit only contributes if its market also reports at least one "
        f"comparison vegetable in the same weeks; otherwise onion is the only commodity in that market-week and its "
        f"price is fully absorbed by the market×week effect. Here **{idt['onion_units_identifying_with_market_week_fe']} "
        f"of {idt['onion_units_total']} onion units** are in the {idt['markets_with_onion_and_controls']} markets "
        f"that report both. The {len(idt['onion_only_markets'])} onion-only yards drop out of specification (3). "
        f"Specification (2), which uses all {idt['onion_units_total']} onion units, gives {f_lp(twfe.coef)} "
        f"against {f_lp(b['main']['estimate'])} for the main specification.")
    with st.expander(f"Onion-only markets ({len(idt['onion_only_markets'])}), absorbed by market×week effects"):
        st.write(", ".join(m.split("|", 1)[1] + f" ({m.split('|')[0]})" for m in idt["onion_only_markets"]))
    source("`analysis.identifying_units`, live.")


# =========================================================================== page 4: event study
def page_event_study() -> None:
    es = C.event_study("primary")
    pr = D.event("primary")
    st.title("Event study")
    st.caption("Live (computed once per server, then cached): `analysis.event_study_bundle` on the primary event "
               "panel, unit + market×week fixed effects, unit-clustered 95% CIs.")
    width, ref = C._es_args()
    st.plotly_chart(es_figure(es["table"], es["band"],
                              f"Onion vs comparison vegetables around the {f_date(pr.effective_date)} duty withdrawal",
                              f"Weeks relative to {f_date(pr.event_week)} ({width}-week bins)"))
    st.caption(
        f"Reference bin [{ref[0]},{ref[1]}] (normalised to 0); orange = announcement/anticipation weeks. Grey band: "
        f"5th–95th percentile of the same event study when each comparison vegetable is in turn treated as if it "
        f"were onion (onion dropped). Hover for each bin's RI p. Unit-clustered CIs understate uncertainty with one "
        f"treated commodity.")
    crosscheck(es["table"], D.table("primary_event_study"), ["coef", "se", "lower", "upper", "p_ri_bin"],
               "results/tables/primary_event_study.csv")

    st.subheader("Pre-trend test")
    pre = es["pretest"]
    c = st.columns(3)
    c[0].metric("RI pre-trend p", f_p(pre["p_ri"]), border=True,
                help=f"Rank of onion's pre-bin Wald statistic among {pre['n_placebos']} placebo commodities.")
    c[1].metric("Unit-clustered Wald p", f_p(pre["p_value"]), border=True,
                help=f"Joint test that the pre bins {', '.join(pre['bins'])} are zero; F({pre['df_num']}, {pre['df_den']:.0f}).")
    c[2].metric("Placebo commodities", pre["n_placebos"], border=True)
    if pre["p_ri"] > 0.10:
        st.info(
            f"The pre-trend test using randomisation inference (RI) did not detect a difference (p = {f_p(pre['p_ri'])}). "
            f"**This does not establish parallel trends.** The unit-clustered Wald test does reject "
            f"(p = {f_p(pre['p_value'])}), but the Monte Carlo shows that this test over-rejects heavily in this design.")
    else:
        st.warning(f"The RI pre-trend test gives p = {f_p(pre['p_ri'])} (pre-registered threshold 0.10).")
    source("live; cross-checked with `results/summary.json` → `primary_pretrend`.")

    with st.expander("Weekly (unbinned) event study, supplementary"):
        wk = es["weekly"]
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=list(wk.event_time) + list(wk.event_time[::-1]), y=list(wk.upper) + list(wk.lower[::-1]),
                                 fill="toself", fillcolor="rgba(42,120,214,0.15)", line=dict(width=0), hoverinfo="skip",
                                 name="95% CI (unit-clustered)"))
        fig.add_trace(go.Scatter(x=wk.event_time, y=wk.coef, mode="lines+markers", line=dict(color=BLUE), name="Estimate",
                                 hovertemplate="Week %{x}<br>%{y:.3f}<extra></extra>"))
        fig.add_hline(y=0, line=dict(color=GREY, width=1))
        fig.add_vline(x=-0.5, line=dict(color=BLUE, dash="dot", width=1))
        fig.update_layout(height=400, xaxis_title=f"Weeks relative to {f_date(pr.event_week)}",
                          yaxis_title="Estimate (log points)", margin=dict(t=30))
        st.plotly_chart(fig)
        st.caption(f"Reference week {ref[1]}.")
        crosscheck(wk, D.table("primary_event_study_weekly"), ["coef", "se", "lower", "upper"],
                   "results/tables/primary_event_study_weekly.csv")

    st.subheader("Is it seasonality? The 2026 placebo year")
    py = D.event("placebo_year")
    comp = C.placebo_year_comparison()
    fig = go.Figure()
    for (year, g), col, off in zip(comp.groupby("year", sort=False), [BLUE, ORANGE], [-0.4, 0.4]):
        fig.add_trace(go.Scatter(
            x=g["mid"] + off, y=g["coef"], mode="markers+lines", name=year, line=dict(color=col, width=1),
            marker=dict(color=col, size=8),
            error_y=dict(type="data", symmetric=False, array=g["upper"] - g["coef"], arrayminus=g["coef"] - g["lower"],
                         color=col, thickness=1.2, width=3),
            customdata=np.column_stack([g["bin"], g["p_ri_bin"].map(f_p)]),
            hovertemplate=year + "<br>Bin %{customdata[0]}<br>%{y:.3f}<br>RI p %{customdata[1]}<extra></extra>"))
    fig.add_hline(y=0, line=dict(color=GREY, width=1))
    fig.add_vline(x=-0.5, line=dict(color=GREY, dash="dot", width=1))
    fig.update_layout(height=430, xaxis_title="Weeks relative to the event week", yaxis_title="Estimate (log points)",
                      legend=dict(orientation="h", yanchor="top", y=-0.18), margin=dict(t=30))
    st.plotly_chart(fig)
    crosscheck(comp, D.table("event_study_2025_vs_2026"), ["coef", "se", "lower", "upper", "p_ri_bin"],
               "results/tables/event_study_2025_vs_2026.csv")
    rp, ry = C.ri("primary")["summary"], C.ri("placebo_year")["summary"]
    S = D.summary()["placebo_year"]
    c = st.columns(3)
    c[0].metric("2025 (policy year)", f_lp(rp["estimate"]), f"RI p {f_p(rp['p_value_coef'])}", delta_color="off", border=True)
    c[1].metric(f"2026 (same calendar dates, event week {f_date(py.event_week)})", f_lp(ry["estimate"]),
                f"RI p {f_p(ry['p_value_coef'])}", delta_color="off", border=True)
    c[2].metric("2025 − 2026 (saved)", f_lp(S["ddd_2025_minus_2026"]),
                f"RI p {f_p(S['ddd_p_ri'])} (J = {S['ddd_n_placebos']})", delta_color="off", border=True)
    st.markdown(
        f"In 2026 onion did **not** fall relative to the vegetables after April "
        f"({f_pct(C.pct(ry['estimate']))}). A generic \"onion always collapses relative to vegetables after the rabi "
        f"harvest\" story does not fit; the 2025 fall was specific to 2025. That is consistent with the 2025-specific "
        f"shocks (the Bangladesh import stop, a large 2025 rabi crop), and also with a 2025 policy effect, but only a "
        f"*negative* one, which economic theory does not predict for duty removal.")
    source("2025 and 2026 estimates live (`analysis.ri_summary`); the 2025 − 2026 difference and its RI p are read "
           "from `results/summary.json` → `placebo_year`.")


# =========================================================================== page 5: inference
def page_inference() -> None:
    R = C.ri("primary")
    r, pl = R["summary"], R["placebos"]
    st.title("Inference with one treated commodity")
    st.markdown(
        "Onion is the only treated commodity. With one treated commodity, clustered standard errors over-reject "
        "in simulation (see the Monte Carlo at the end of this page). The project's primary inference is **placebo-commodity randomisation inference (RI)**: pretend each "
        "comparison vegetable had been treated on the same date (onion dropped), re-estimate, and ask how unusual "
        "onion's estimate is among these placebos.")

    st.subheader("Placebo-commodity randomisation inference (live)")
    d = pd.concat([pl[["canonical_name", "estimate"]].assign(kind="Placebo vegetable"),
                   pd.DataFrame({"canonical_name": ["Onion (actual)"], "estimate": [r["estimate"]], "kind": ["Onion"]})])
    d = d.sort_values("estimate")
    fig = go.Figure(go.Bar(x=d.estimate, y=d.canonical_name, orientation="h",
                           marker_color=[BLUE if k == "Onion" else GREY for k in d.kind],
                           hovertemplate="%{y}: %{x:.3f}<extra></extra>"))
    fig.add_vline(x=0, line=dict(color=DARK, width=1))
    fig.update_layout(height=620, xaxis_title="DiD estimate (log points), unit + market×week FE", margin=dict(t=20))
    st.plotly_chart(fig)
    J = r["n_placebos"]
    c = st.columns(3)
    c[0].metric("RI p, |coefficient| (primary)", f_p(r["p_value_coef"]), border=True)
    c[1].metric("RI p, |t|", f_p(r["p_value_t"]), border=True)
    c[2].metric("RI p, volatility-standardised", f_p(r["p_value_standardised"]), border=True)
    c = st.columns(3)
    c[0].metric("95% RI set (log points)", f"[{f_lp(r['ci95'][0])}, {f_lp(r['ci95'][1])}]", f_set_pct(*r["ci95"]),
                delta_color="off", border=True)
    c[1].metric("90% RI set (log points)", f"[{f_lp(r['ci90'][0])}, {f_lp(r['ci90'][1])}]", f_set_pct(*r["ci90"]),
                delta_color="off", border=True)
    c[2].metric("Minimum attainable p = 1/(J+1)", f_p(r["min_attainable_p"]), f"J = {J} placebos", delta_color="off",
                border=True)
    n_ge = int((pl.estimate.abs() >= abs(r["estimate"])).sum())
    st.markdown(
        f"The two-sided p-value is (1 + number of placebos with |estimate| ≥ |onion's|) / (J + 1) = "
        f"(1 + {n_ge}) / ({J} + 1). Even if onion is more extreme than every placebo, the count in the numerator "
        f"is still 1 (onion itself), so **the smallest attainable p is 1/(J+1) = {f_p(r['min_attainable_p'])}**. "
        f"The confidence sets invert the test: they contain every effect size b₀ that would not be rejected, which "
        f"here is the estimate ± the appropriate order statistic of the placebo |estimates|. The set is wide because "
        f"vegetable prices are volatile.")
    crosscheck(pd.DataFrame([[r["p_value_coef"], r["p_value_t"], r["p_value_standardised"], *r["ci95"], *r["ci90"]]]),
               pd.DataFrame([[S_(k) for k in ("p_value_coef", "p_value_t", "p_value_standardised")]
                             + D.summary()["primary_ri"]["ci95"] + D.summary()["primary_ri"]["ci90"]]),
               list(range(7)), "results/summary.json → primary_ri")

    st.subheader("In-time placebos: fake event dates (live)")
    pdt = C.placebo_dates()
    fig = go.Figure(go.Bar(x=pdt.fake_week, y=pdt.estimate, marker_color=GREY,
                           error_y=dict(type="data", array=1.96 * pdt.se_cluster, color=GREY),
                           hovertemplate="Fake event week %{x}<br>%{y:.3f}<extra></extra>", name="Placebo date"))
    fig.add_hline(y=r["estimate"], line=dict(color=BLUE, dash="dash"),
                  annotation_text=f"Actual estimate {f_lp(r['estimate'])}", annotation_position="bottom left")
    fig.add_hline(y=0, line=dict(color=DARK, width=1))
    fig.update_layout(height=400, xaxis_title="Fake event week (pre-period data only)",
                      yaxis_title="DiD estimate (log points)", margin=dict(t=30))
    st.plotly_chart(fig)
    pr = D.event("primary")
    st.caption(f"Each bar re-estimates the main specification on pre-period data only ({f_date(pr.pre_start)} – "
               f"{f_date(pr.pre_end)}) with a fake event week; whiskers ±1.96 unit-clustered SE. {len(pdt)} fake dates, "
               f"estimates from {f_lp(pdt.estimate.min())} to {f_lp(pdt.estimate.max())}.")
    crosscheck(pdt, D.table("primary_placebo_dates"), ["estimate", "se_cluster", "p_cluster"],
               "results/tables/primary_placebo_dates.csv")

    st.subheader("Inference comparison")
    live = C.clustering_live().assign(source="live")
    saved = D.table("primary_inference_comparison")
    wcr = saved[saved.method.str.startswith("Wild")].assign(source="saved result")
    ri_rows = pd.DataFrame([
        {"method": "Placebo-commodity RI, |coefficient| (PRIMARY)", "estimate": r["estimate"], "p_value": r["p_value_coef"],
         "ci95_lower": r["ci95"][0], "ci95_upper": r["ci95"][1], "n_clusters": str(J + 1), "source": "live"},
        {"method": "Placebo-commodity RI, |t| (unit-clustered t)", "estimate": r["estimate"], "p_value": r["p_value_t"],
         "n_clusters": str(J + 1), "source": "live"},
        {"method": "Placebo-commodity RI, volatility-standardised", "estimate": r["estimate"],
         "p_value": r["p_value_standardised"], "n_clusters": str(J + 1), "source": "live"},
    ])
    tab = pd.concat([live, wcr, ri_rows], ignore_index=True)
    tab["n_clusters"] = tab["n_clusters"].fillna("").astype(str)
    st.dataframe(tab[["method", "estimate", "se", "p_value", "ci95_lower", "ci95_upper", "n_clusters", "source"]],
                 hide_index=True, column_config={
                     "estimate": st.column_config.NumberColumn(format="%.4f"),
                     "se": st.column_config.NumberColumn(format="%.4f"),
                     "p_value": st.column_config.NumberColumn("p-value", format="%.3g"),
                     "ci95_lower": st.column_config.NumberColumn(format="%.3f"),
                     "ci95_upper": st.column_config.NumberColumn(format="%.3f"),
                     "n_clusters": "clusters / commodities"})
    st.caption("Wild cluster restricted bootstrap rows (Webb weights, B = "
               f"{D.summary()['bootstrap_B']}) are **saved results** from `results/tables/primary_inference_comparison.csv`; "
               "every other row is computed live.")
    crosscheck(live, saved.iloc[:len(live)], ["se", "p_value", "ci95_lower", "ci95_upper"],
               "results/tables/primary_inference_comparison.csv")

    st.subheader("Monte Carlo on SIMULATED data (saved)")
    st.error("**SIMULATED data.** These rates come from synthetic panels with a known effect "
             "(`results/simulation/monte_carlo_inference.csv`). They are not real policy effects.", icon="🧪")
    monte_carlo_section()


def S_(k: str) -> float:
    return D.summary()["primary_ri"][k]


MC_LABELS = {
    "iid": "IID standard errors (not a clustered method)",
    "cluster_unit": "Clustered by unit (commodity × market)",
    "cluster_market": "Clustered by market",
    "cluster_commodity": "Clustered by commodity",
    "cluster_unit_week": "Two-way clustered: unit and week",
    "ri_coef": "Placebo-commodity RI, |coefficient|",
    "ri_t": "Placebo-commodity RI, |t|",
    "ri_std": "Placebo-commodity RI, volatility-standardised",
    "wcr_commodity_code": "Wild cluster restricted bootstrap, by commodity",
    "wcr_market_id": "Wild cluster restricted bootstrap, by market",
}


def monte_carlo_section() -> None:
    mc = D.monte_carlo()
    rates = mc[mc.method.isin(MC_LABELS)].copy()
    rates["Method"] = rates.method.map(MC_LABELS)
    taus = sorted(rates.tau.unique())
    null_tau, alt_tau = taus[0], taus[-1]
    size = rates[rates.tau == null_tau].set_index("Method")
    power = rates[rates.tau == alt_tau].set_index("Method")
    tab = pd.DataFrame({f"Rejection rate at 5%, τ = {null_tau:g} (size)": size.reject_rate_5pct,
                        f"Rejection rate at 10%, τ = {null_tau:g}": size.reject_rate_10pct,
                        f"Rejection rate at 5%, τ = {alt_tau:g} (power)": power.reject_rate_5pct}).loc[list(MC_LABELS.values())]
    fig = go.Figure(go.Bar(y=tab.index, x=tab.iloc[:, 0], orientation="h",
                           marker_color=[BLUE if "RI" in i else GREY for i in tab.index],
                           hovertemplate="%{y}: %{x:.3f}<extra></extra>"))
    fig.add_vline(x=0.05, line=dict(color=ORANGE, dash="dash"), annotation_text="nominal 5%",
                  annotation_position="top right")
    fig.update_layout(height=420, xaxis_title=f"Share of simulations rejecting at 5% when the true effect is τ = {null_tau:g}",
                      yaxis=dict(autorange="reversed"), margin=dict(t=30))
    st.plotly_chart(fig)
    st.dataframe(tab.style.format("{:.3f}"))
    extra = mc[mc.method.isin(["estimate_bias", "estimate_rmse", "ri_ci95_coverage"])]
    st.caption(
        "With no true effect, a valid 5% test should reject about 5% of the time. Rows are exactly as in the CSV: "
        "IID is not a clustered method; the two-way row clusters by unit and week. "
        + "; ".join(f"{m.replace('_', ' ')} at τ = {t:g}: {v:.4f}" for t, m, v in
                    extra[["tau", "method", "value"]].itertuples(index=False)) + ".")


# =========================================================================== page 6: robustness
NEEDS_RAW = ("R4c", "R8")
RECORD_LEVEL = ("R5d", "R9")


def availability(label: str) -> str:
    if label.startswith(NEEDS_RAW):
        return "Saved: needs raw data (not on Cloud)"
    if label.startswith(RECORD_LEVEL):
        return "Saved: rebuilt from record-level data in run_analysis.py"
    return "Saved for speed"


def page_robustness() -> None:
    rob = D.table("robustness_summary")
    rob["availability"] = rob.label.map(availability)
    st.title("Robustness (saved results)")
    st.caption("From `results/tables/robustness_summary.csv` and `robustness_leave_one_commodity_out.csv`, produced by "
               "`scripts/run_analysis.py`. Not re-run in the app: checks R4c and R8 need the raw Agmarknet files, "
               "which are not in the repository; R5d and R9 were rebuilt from record-level data; the rest are saved so "
               "the page loads instantly.")
    plot = rob[~rob.label.str.contains("level")].iloc[::-1]
    main = plot.is_main.eq(True)
    fig = go.Figure(go.Scatter(
        x=plot.estimate, y=plot.label, mode="markers",
        marker=dict(color=np.where(main, BLUE, DARK), size=np.where(main, 12, 8)),
        error_x=dict(type="data", symmetric=False, array=plot.upper - plot.estimate,
                     arrayminus=plot.estimate - plot.lower, color=GREY),
        customdata=np.column_stack([plot.p_ri.map(f_p), plot.note.fillna(""), plot.availability]),
        hovertemplate="%{y}<br>Estimate %{x:.3f}<br>RI p %{customdata[0]}<br>%{customdata[1]}<br>%{customdata[2]}<extra></extra>"))
    fig.add_vline(x=0, line=dict(color=GREY, width=1))
    fig.add_vline(x=float(rob[rob.is_main.eq(True)].estimate.iloc[0]), line=dict(color=BLUE, dash="dot"))
    fig.update_layout(height=760, xaxis_title="Estimate (log points); bars = unit-clustered 95% CI unless noted",
                      margin=dict(t=20, l=10))
    st.plotly_chart(fig)
    st.caption("Unit-clustered CIs understate uncertainty (one treated commodity); see the RI p-values in the table. "
               "The level outcome (R4a, Rs/quintal) is in the table but omitted from the chart (different scale).")
    st.dataframe(rob[["group", "label", "estimate", "pct", "se_unit", "p_ri", "ri_ci95_lower", "ri_ci95_upper",
                      "nobs", "n_placebos", "note", "availability"]],
                 hide_index=True, column_config={
                     "estimate": st.column_config.NumberColumn(format="%.3f"),
                     "pct": st.column_config.NumberColumn("% effect", format="%.1f%%"),
                     "se_unit": st.column_config.NumberColumn("SE (unit)", format="%.3f"),
                     "p_ri": st.column_config.NumberColumn("RI p", format="%.3f"),
                     "ri_ci95_lower": st.column_config.NumberColumn("RI 95% lower", format="%.3f"),
                     "ri_ci95_upper": st.column_config.NumberColumn("RI 95% upper", format="%.3f"),
                     "nobs": st.column_config.NumberColumn("Obs.", format="%d"),
                     "n_placebos": st.column_config.NumberColumn("J", format="%d")})
    st.markdown(
        "**Read-across** (from `docs/RESULTS_INTERPRETATION.md`): the size of the relative fall is very stable across "
        "cleaning, sample, frequency and fixed-effect choices. Three checks weaken the *statistical* case: removing "
        "commodity-specific linear pre-trends (R10), the short windows (R2a/b), and the level outcome (R4a).")

    st.subheader("Leave one comparison vegetable out")
    loo = D.table("robustness_leave_one_commodity_out").sort_values("estimate")
    main_b = float(rob[rob.is_main.eq(True)].estimate.iloc[0])
    fig = go.Figure(go.Scatter(x=loo.estimate, y=loo.dropped, mode="markers", marker=dict(color=DARK),
                               error_x=dict(type="data", array=1.96 * loo.se_unit, color=GREY),
                               hovertemplate="Without %{y}: %{x:.4f}<extra></extra>"))
    fig.add_vline(x=main_b, line=dict(color=BLUE, dash="dot"), annotation_text="main estimate")
    fig.update_layout(height=560, xaxis_title="Estimate (log points) with one vegetable dropped; ±1.96 unit-clustered SE",
                      margin=dict(t=30))
    st.plotly_chart(fig)
    st.caption("You can reproduce any of these rows live on the **Sensitivity explorer** page by deselecting one vegetable.")


# =========================================================================== page 7: other designs
def page_other() -> None:
    sec = D.event("secondary")
    st.title("Other designs")

    st.subheader(f"Secondary event: {f_date(sec.effective_date)} duty cut (live)")
    st.caption(f"{sec.description}. Same functions and specification as the primary design, on "
               f"`data/processed/event_panel_{sec.name}.csv.gz`.")
    b, R, es = C.baseline("secondary"), C.ri("secondary")["summary"], C.event_study("secondary")
    c = st.columns(4)
    c[0].metric("Estimate (log points)", f_lp(b["main"]["estimate"]), f_pct(b["main"]["pct"]), delta_color="off", border=True)
    c[1].metric("RI p", f_p(R["p_value_coef"]), f"J = {R['n_placebos']}", delta_color="off", border=True)
    c[2].metric("95% RI set", f"[{f_lp(R['ci95'][0])}, {f_lp(R['ci95'][1])}]", delta_color="off", border=True)
    c[3].metric("RI pre-trend p", f_p(es["pretest"]["p_ri"]), f"clustered Wald p {f_p(es['pretest']['p_value'])}",
                delta_color="off", border=True)
    st.plotly_chart(es_figure(es["table"], es["band"], "Event study around the secondary event",
                              f"Weeks relative to {f_date(sec.event_week)}"))
    crosscheck(es["table"], D.table("secondary_event_study"), ["coef", "se", "lower", "upper", "p_ri_bin"],
               "results/tables/secondary_event_study.csv")
    crosscheck(b["regressions"], D.table("secondary_regressions"), ["coef", "se_unit_cluster"],
               "results/tables/secondary_regressions.csv")
    st.warning(
        f"**No reliable evidence.** The RI p-value is {f_p(R['p_value_coef'])} and the RI 95% set includes 0. The RI "
        f"pre-trend test gives p = {f_p(es['pretest']['p_ri'])}, which fails the pre-registered 0.10 threshold. Onion "
        f"was already rising relative to vegetables through the pre-period, so parallel trends is not credible.")

    st.subheader("Differential exposure: Nashik triple difference (saved)")
    dx = D.summary()["differential_exposure"]
    st.caption("Onion × Nashik × Post, with unit, market×week and commodity×week fixed effects. Saved results from "
               "`results/summary.json` → `differential_exposure` and `results/tables/exposure_placebo_commodities.csv` "
               "(not re-run: the market-level wild bootstrap uses B = "
               f"{D.summary()['bootstrap_B']} draws).")
    c = st.columns(4)
    c[0].metric("θ (log points)", f_lp(dx["estimate"]), f_pct(C.pct(dx["estimate"])), delta_color="off", border=True)
    c[1].metric("RI p", f_p(dx["p_ri"]), f"J = {dx['n_placebos']} vegetables", delta_color="off", border=True)
    c[2].metric("Wild bootstrap p (market)", f_p(dx["p_wcr_market"]), f"{dx['n_market_clusters']} clusters",
                delta_color="off", border=True)
    c[3].metric("Unit / market-clustered p", f"{f_p(dx['p_unit_id'])} / {f_p(dx['p_market_id'])}", border=True)
    ex = D.table("exposure_placebo_commodities").sort_values("estimate")
    fig = go.Figure(go.Bar(x=ex.estimate, y=ex.commodity, orientation="h", marker_color=GREY,
                           hovertemplate="%{y}: %{x:.3f}<extra></extra>", name="Placebo vegetables"))
    fig.add_vline(x=dx["estimate"], line=dict(color=BLUE, dash="dash"), annotation_text=f"Onion θ = {f_lp(dx['estimate'])}")
    fig.update_layout(height=460, xaxis_title="Triple-difference estimate (log points)", margin=dict(t=30))
    st.plotly_chart(fig)
    idt = C.baseline("primary")["ident"]
    onion_mkts = set(C.main_sample("primary").query("treated == 1").market_id)
    n_nashik_ident = sum(m.startswith("Nashik|") for m in onion_mkts - set(idt["onion_only_markets"]))
    st.markdown(
        f"Nashik onion fell somewhat more than onion in the other districts relative to vegetables. That is the "
        f"direction expected if the export-hub district was hit harder by the export-demand collapse. It is **not "
        f"distinguishable from vegetable placebos**, and it rests on only {n_nashik_ident} identifying Nashik onion "
        f"markets (Nashik markets that also report vegetables; {dx['onion_units_exposed']} Nashik onion units in "
        f"total, {dx['onion_units_other']} elsewhere).")


# =========================================================================== page 8: sensitivity explorer
def page_sensitivity() -> None:
    cfg = D.config()
    st.title("Sensitivity explorer")
    st.warning("**Exploration only. These variations are not part of the pre-registered analysis. "
               "Published results are on the other pages.**", icon="🧭")
    s0 = C.main_sample("primary")
    names = D.commodity_names()
    ctrl_codes = sorted(int(c) for c in s0[s0.treated == 0].commodity_code.unique())
    max_post = int(s0[s0.period == "post"].event_time.max()) + 1

    vegs = st.multiselect("Comparison vegetables", ctrl_codes, default=ctrl_codes, format_func=lambda c: names[c],
                          key="sx_vegs")
    c1, c2 = st.columns(2)
    districts = c1.multiselect("Districts", list(cfg["analysis_districts"]), default=list(cfg["analysis_districts"]),
                               key="sx_districts")
    fe_label = c2.radio("Fixed effects", list(C.FE_CHOICES), key="sx_fe")
    post_weeks = st.slider("Number of post weeks", 1, max_post, max_post, key="sx_post")
    st.caption("The committed primary event panel is subset to your selection. The pre-registered eligibility rules "
               "(coverage and minimum units per commodity) are **not** re-applied. Anticipation weeks stay excluded; "
               "standard errors are unit-clustered.")
    if not districts:
        st.info("Select at least one district.")
        return

    res = C.sensitivity(tuple(sorted(vegs)), tuple(districts), int(post_weeks), fe_label)
    for w in res["warnings"]:
        st.warning(w)
    if "estimate" in res:
        c = st.columns(4)
        c[0].metric("Estimate (log points)", f_lp(res["estimate"]), border=True)
        c[1].metric("Relative change", f_pct(res["pct"]), border=True)
        c[2].metric("SE (unit-clustered)", f"{res['se_unit']:.4f}", border=True)
        c[3].metric("Observations", f"{res['nobs']:,}", border=True)
        c = st.columns(4)
        c[0].metric("Identifying onion units", f"{res['identifying_onion_units']} of {res['onion_units']}", border=True)
        if "p_ri" in res:
            c[1].metric("RI p", f_p(res["p_ri"]), f"J = {res['n_placebos']}", delta_color="off", border=True)
            c[2].metric("95% RI set", f"[{f_lp(res['ri_ci95'][0])}, {f_lp(res['ri_ci95'][1])}]",
                        f_set_pct(*res["ri_ci95"]) if np.isfinite(res["ri_ci95"]).all() else "unbounded",
                        delta_color="off", border=True)
        else:
            c[1].metric("RI p", "not shown", border=True)
            c[2].metric("95% RI set", "not shown", border=True)
        c[3].metric("Minimum attainable p = 1/(J+1)", f_p(res["min_attainable_p"]),
                    f"{res['comparison_commodities']} comparison commodities", delta_color="off", border=True)
        pub = D.summary()
        is_default = (sorted(vegs) == ctrl_codes and list(districts) == list(cfg["analysis_districts"])
                      and post_weeks == max_post and fe_label == list(C.FE_CHOICES)[0])
        if is_default:
            same = abs(res["estimate"] - pub["primary_main"]["estimate"]) < 1e-10 and \
                abs(res.get("p_ri", np.nan) - pub["primary_ri"]["p_value_coef"]) < 1e-10
            (st.success if same else st.error)(
                f"Default selection: {'equals' if same else 'DOES NOT equal'} the published main estimate "
                f"({f_lp(pub['primary_main']['estimate'])}, RI p {f_p(pub['primary_ri']['p_value_coef'])}, "
                f"`results/summary.json`).")
        else:
            st.caption(f"Published main estimate for comparison: {f_lp(pub['primary_main']['estimate'])} "
                       f"(RI p {f_p(pub['primary_ri']['p_value_coef'])}).")
    else:
        st.caption(f"{res['nobs']:,} observations, {res['onion_units']} onion units, "
                   f"{res['comparison_commodities']} comparison commodities in the selection.")


# =========================================================================== page 9: data and method notes
def page_notes() -> None:
    cfg = D.config()
    st.title("Data and method notes")
    st.subheader("Data source")
    st.markdown(
        "Agmarknet (Directorate of Marketing & Inspection), variety-wise daily market prices, via data.gov.in. "
        "The dashboard uses derived weekly panels committed in the repository; raw files are not redistributed.")
    st.markdown(
        "Prices are modal wholesale prices in Rs/quintal; commodities quoted in other units are excluded. The "
        "panel's unit is commodity × market × week: the weekly median of the daily price, where the daily price is the "
        "median modal price across all variety/grade reports. Weeks with no reports are absent, never imputed.")
    p = cfg["panel"]
    st.markdown(
        f"Sample rules (pre-registered, `configs/config.yaml`): a commodity × market unit is eligible if it is observed "
        f"in at least {p['min_unit_week_coverage']:.0%} of pre weeks and {p['min_unit_week_coverage']:.0%} of post weeks; "
        f"a commodity enters only with at least {p['min_units_per_commodity']} eligible units. Analysis districts: "
        f"{join_and(cfg['analysis_districts'])}.")
    st.subheader("Simulated data")
    st.markdown("Simulated data (`data/simulated/`, `results/simulation/`) are synthetic and labelled as such. They "
                "exist only to check the estimators and inference methods, and are never real policy effects.")
    st.subheader("Live vs saved")
    st.markdown(
        "Live numbers are computed by the project's own functions in `src/did_analysis` on `data/processed/*.csv.gz` "
        "with the published arguments, and are cross-checked on each page against the committed tables. Saved numbers "
        "are read from `results/summary.json`, `results/tables/*.csv` and `results/simulation/*.csv`.")
    st.subheader("Links")
    st.markdown(f"- [GitHub repository]({D.REPO_URL})\n- [Results and interpretation]({D.RESULTS_DOC_URL})")


# =========================================================================== navigation
PAGES = [
    (page_overview, "Overview", "🏠", "overview"),
    (page_prices, "Price explorer", "📈", "prices"),
    (page_did, "DiD estimate", "🧮", "did"),
    (page_event_study, "Event study", "📊", "event-study"),
    (page_inference, "Inference", "🎲", "inference"),
    (page_robustness, "Robustness", "🧱", "robustness"),
    (page_other, "Other designs", "🔀", "other-designs"),
    (page_sensitivity, "Sensitivity explorer", "🧭", "sensitivity"),
    (page_notes, "Data and method notes", "📄", "notes"),
]


def main() -> None:
    st.set_page_config(page_title="Onion export policy · DiD dashboard", page_icon="🧅", layout="wide")
    nav = st.navigation([st.Page(fn, title=t, icon=i, url_path=u, default=(fn is page_overview))
                         for fn, t, i, u in PAGES])
    st.sidebar.caption("Agmarknet onion export-policy DiD. Read-only dashboard; numbers are live or read from "
                       "committed results.")
    nav.run()


if __name__ == "__main__":
    main()
