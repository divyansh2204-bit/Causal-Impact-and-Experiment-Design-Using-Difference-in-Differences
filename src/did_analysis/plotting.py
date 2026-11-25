"""Matplotlib figures with a consistent, accessible style.

Colours follow a validated categorical order (blue, orange, aqua, yellow ...); text is
never drawn in series colours; grids and axes are recessive. Every figure carries a
source line.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402

SURFACE = "#fcfcfb"
TEXT = "#0b0b0b"
TEXT2 = "#52514e"
GRID = "#e4e3df"
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
NEUTRAL = "#9a9893"
TREATED, CONTROL = SERIES[0], SERIES[1]
SEQ = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]
SOURCE = "Source: Agmarknet variety-wise daily market prices (data.gov.in); project calculations."

EVENTS = {
    "Ban lifted, 40% duty + MEP\n(4 May 2024)": "2024-05-04",
    "Duty 40%→20%, MEP removed\n(13 Sep 2024)": "2024-09-13",
    "20% duty withdrawn\n(1 Apr 2025)": "2025-04-01",
}


def setup() -> None:
    plt.rcParams.update({
        "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
        "axes.edgecolor": GRID, "axes.labelcolor": TEXT2, "axes.titlecolor": TEXT,
        "xtick.color": TEXT2, "ytick.color": TEXT2, "text.color": TEXT,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
        "axes.spines.top": False, "axes.spines.right": False,
        "font.size": 9.5, "axes.titlesize": 11.5, "axes.titleweight": "bold",
        "axes.titlelocation": "left", "legend.frameon": False, "lines.linewidth": 2.0,
        "figure.dpi": 110, "savefig.dpi": 160, "savefig.bbox": "tight",
    })


def finish(fig, path: Path, source: str = SOURCE, note: str | None = None) -> Path:
    txt = source if not note else f"{note}\n{source}"
    fig.text(0.0, -0.02, txt, ha="left", va="top", fontsize=7.8, color=TEXT2, transform=fig.transFigure)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)
    return path


def event_lines(ax, events: dict[str, str] | None = None, ymax_frac: float = 0.98, label: bool = True) -> None:
    lo, hi = ax.get_ylim()
    for i, (lab, d) in enumerate((events or EVENTS).items()):
        x = pd.Timestamp(d)
        ax.axvline(x, color=TEXT2, lw=0.9, ls="--", zorder=1)
        if label:  # stagger labels vertically so neighbouring events never collide
            y = hi - (hi - lo) * (0.02 + 0.13 * (i % 3))
            ax.text(x, y, " " + lab, va="top", ha="left", fontsize=7.3, color=TEXT2,
                    bbox={"facecolor": SURFACE, "edgecolor": "none", "pad": 1.0})


def date_axis(ax, interval: int = 2) -> None:
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=interval))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b\n%Y"))


# --------------------------------------------------------------------------- EDA figures
def coverage_monthly(monthly: pd.DataFrame, path: Path) -> Path:
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8), sharex=True)
    order = ["Nashik", "Pune", "Kolar", "Bengaluru"]
    for ax, col, title in [(axes[0], "rows_all", "All commodities"), (axes[1], "rows_onion", "Onion (code 23)")]:
        for i, d in enumerate(order):
            g = monthly[monthly.district == d]
            if g.empty:
                continue
            x = pd.to_datetime(g.month)
            ax.plot(x, g[col], color=SERIES[i], marker="o", ms=3, label=d)
        ax.axvspan(pd.Timestamp("2024-04-01"), pd.Timestamp("2024-04-30"), color=SEQ[0], zorder=0)
        ax.axvline(pd.Timestamp("2025-11-01"), color=TEXT2, lw=0.9, ls=":")
        ax.set_title(title)
        ax.set_ylabel("Price records per month")
        date_axis(ax, 4)
    axes[0].text(pd.Timestamp("2024-04-15"), axes[0].get_ylim()[1] * 0.97, "Apr 2024\ngap", ha="center", va="top", fontsize=7.5, color=TEXT2)
    axes[0].text(pd.Timestamp("2025-11-05"), axes[0].get_ylim()[1] * 0.97, " market\n renaming", ha="left", va="top", fontsize=7.5, color=TEXT2)
    axes[1].legend(loc="upper left", ncols=4, fontsize=8)
    fig.suptitle("Data coverage: monthly price records by district, Jan 2024 – Oct 2026", x=0.0, y=1.04, ha="left", fontweight="bold")
    return finish(fig, path, note="Shaded: April 2024 (thin reporting). Dotted: Nov 2025 market renaming (duplicate reports under old and new names). Bengaluru data start Apr 2026.")


def april_gap_daily(daily_rows: pd.DataFrame, path: Path) -> Path:
    fig, ax = plt.subplots(figsize=(10, 3.4))
    for i, d in enumerate(["Nashik", "Pune", "Kolar"]):
        if d in daily_rows:
            ax.plot(pd.to_datetime(daily_rows["date"]), daily_rows[d], color=SERIES[i], lw=1.6, label=d)
    ax.axvspan(pd.Timestamp("2024-04-01"), pd.Timestamp("2024-04-30"), color=SEQ[0], zorder=0)
    ax.axvline(pd.Timestamp("2024-05-04"), color=TEXT2, ls="--", lw=0.9)
    ax.text(pd.Timestamp("2024-05-04"), ax.get_ylim()[1], " export ban lifted (4 May)", va="top", fontsize=7.5, color=TEXT2)
    ax.set_ylabel("Price records per day")
    ax.set_title("The April 2024 reporting gap: daily price records, 1 Mar – 31 May 2024")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.legend(loc="lower left", ncols=3)
    return finish(fig, path)


def onion_price_trends(weekly: pd.DataFrame, path: Path) -> Path:
    on = weekly[(weekly.commodity_code == 23) & weekly.district.isin(["Nashik", "Pune", "Kolar"])]
    g = on.groupby(["district", "week"])["price"].median().reset_index()
    fig, ax = plt.subplots(figsize=(11, 4.2))
    for i, d in enumerate(["Nashik", "Pune", "Kolar"]):
        s = g[g.district == d]
        ax.plot(s.week, s.price, color=SERIES[i], lw=1.6, label=d)
    ax.set_ylabel("Onion modal price (Rs/quintal, weekly median across markets)")
    ax.set_title("Onion wholesale prices and export-policy changes, Jan 2024 – Oct 2026")
    date_axis(ax, 3)
    ax.set_ylim(0, None)
    event_lines(ax)
    ax.axvspan(pd.Timestamp("2024-09-16"), pd.Timestamp("2025-09-28"), color=SEQ[0], alpha=0.45, zorder=0)
    ax.legend(loc="upper right")
    return finish(fig, path, note="Shaded: primary estimation window (16 Sep 2024 – 28 Sep 2025).")


def treated_vs_control(panel: pd.DataFrame, event_week: str, antic: list[str], path: Path, title: str) -> Path:
    """Mean log price (minus each unit's pre-period mean), onion vs comparison vegetables."""
    p = panel.copy()
    pre_mean = p[p.period == "pre"].groupby("unit_id")["log_price"].mean()
    p["y_dm"] = p["log_price"] - p["unit_id"].map(pre_mean)
    g = p.groupby(["treated", "week"])["y_dm"].mean().unstack(0)
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(g.index, g[1], color=TREATED, label="Onion (treated)")
    ax.plot(g.index, g[0], color=CONTROL, label="Comparison vegetables (pooled)")
    for w in antic:
        ax.axvspan(pd.Timestamp(w), pd.Timestamp(w) + pd.Timedelta(days=7), color=SEQ[0], zorder=0)
    ax.axvline(pd.Timestamp(event_week), color=TEXT2, ls="--", lw=0.9)
    ax.axhline(0, color=TEXT2, lw=0.6)
    ax.set_ylabel("Log price relative to unit's pre-period mean")
    ax.set_title(title)
    date_axis(ax, 1)
    ax.legend(loc="best")
    return finish(fig, path, note="Each unit (commodity × market) is centred on its own pre-period mean; lines are means across units. Shaded: announcement/anticipation weeks.")


def price_distributions(panel: pd.DataFrame, path: Path) -> Path:
    p = panel[panel.period != "anticipation"]
    order = p.groupby("commodity")["log_price"].median().sort_values().index
    fig, ax = plt.subplots(figsize=(10, 6))
    pos = np.arange(len(order))
    for j, per in enumerate(["pre", "post"]):
        data = [p[(p.commodity == c) & (p.period == per)]["price"].values for c in order]
        bp = ax.boxplot(data, positions=pos + (j - 0.5) * 0.36, widths=0.3, vert=False, patch_artist=True,
                        showfliers=False, medianprops={"color": TEXT, "lw": 1.2})
        for b in bp["boxes"]:
            b.set(facecolor=SERIES[j], edgecolor=SURFACE, alpha=0.9)
    ax.set_yticks(pos, order)
    ax.set_xscale("log")
    ax.set_xlabel("Weekly modal price (Rs/quintal, log scale)")
    ax.set_title("Price distributions by commodity, pre vs post (primary window)")
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=SERIES[0], label="Pre (16 Sep 2024 – 16 Mar 2025)"),
                       Patch(color=SERIES[1], label="Post (31 Mar – 28 Sep 2025)")], loc="lower right")
    return finish(fig, path, note="Boxes: interquartile range; whiskers 1.5×IQR; outliers not drawn.")


def missing_heatmap(panel: pd.DataFrame, path: Path) -> Path:
    p = panel.copy()
    units = p.groupby("unit_id").agg(c=("commodity", "first"), t=("treated", "first")).sort_values(["t", "c"], ascending=[False, True])
    weeks = sorted(p.week.unique())
    m = p.assign(v=1).pivot_table(index="unit_id", columns="week", values="v", aggfunc="first").reindex(index=units.index, columns=weeks).fillna(0)
    fig, ax = plt.subplots(figsize=(10, 7))
    ax.imshow(m.values, aspect="auto", interpolation="nearest", cmap=ListedColormap(["#ecebe7", SEQ[4]]))
    ax.grid(False)
    ticks = np.arange(0, len(weeks), 4)
    ax.set_xticks(ticks, [pd.Timestamp(weeks[i]).strftime("%d %b\n%Y") for i in ticks], fontsize=7)
    starts = units.reset_index().groupby("c", sort=False).head(1)
    ax.set_yticks(starts.index, starts.c, fontsize=6.5)
    ax.set_xlabel("Week (start Monday)")
    ax.set_title("Missing-data pattern: observed (dark) vs missing (light) unit-weeks, primary sample")
    return finish(fig, path, note="Rows are commodity × market units (onion first); labels mark the first unit of each commodity. Missing weeks are never imputed.")


def market_variation(panel: pd.DataFrame, path: Path) -> Path:
    on = panel[(panel.treated == 1) & (panel.period.isin(["pre", "post"]))]
    g = on.groupby(["market_id", "period"])["price"].median().unstack()
    g = g.sort_values("pre")
    fig, ax = plt.subplots(figsize=(8, max(4, 0.22 * len(g))))
    y = np.arange(len(g))
    ax.hlines(y, g["pre"], g["post"], color=GRID, lw=2)
    ax.plot(g["pre"], y, "o", color=SERIES[0], ms=6, label="Pre median")
    ax.plot(g["post"], y, "o", color=SERIES[1], ms=6, label="Post median")
    ax.set_yticks(y, [s.replace("|", ": ") for s in g.index], fontsize=7.5)
    ax.set_xlabel("Onion modal price (Rs/quintal, median of weekly prices)")
    ax.set_title("Market-level variation in onion prices, pre vs post (primary window)")
    ax.legend(loc="lower right")
    return finish(fig, path)


def seasonality(weekly: pd.DataFrame, path: Path, codes: dict[int, str]) -> Path:
    w = weekly[weekly.district.isin(["Nashik", "Pune", "Kolar"]) & weekly.commodity_code.isin(codes)].copy()
    w["year"] = w.week.dt.year
    w["month"] = w.week.dt.month
    fig, axes = plt.subplots(1, len(codes), figsize=(4.2 * len(codes), 3.6), sharey=False)
    for ax, (code, name) in zip(np.atleast_1d(axes), codes.items()):
        s = w[w.commodity_code == code]
        unit_mean = s.groupby("unit_id")["log_price"].transform("mean")
        s = s.assign(idx=s["log_price"] - unit_mean)
        g = s.groupby(["year", "month"])["idx"].mean().unstack(0)
        for i, yr in enumerate(g.columns):
            ax.plot(g.index, g[yr], color=SERIES[i], marker="o", ms=3, label=str(yr))
        ax.axvline(4, color=TEXT2, lw=0.8, ls="--")
        ax.set_xticks(range(1, 13), list("JFMAMJJASOND"))
        ax.set_title(name)
        ax.set_xlabel("Calendar month")
    np.atleast_1d(axes)[0].set_ylabel("Log price, deviation from unit mean")
    np.atleast_1d(axes)[-1].legend(loc="best", fontsize=8)
    fig.suptitle("Seasonality: monthly price profile by year (dashed line: April)", x=0.0, y=1.06, ha="left", fontweight="bold")
    return finish(fig, path, note="Each commodity × market unit is centred on its own 2024–2026 mean; lines average across units. 2026 runs to October.")


# --------------------------------------------------------------------------- results figures
def event_study_plot(tab: pd.DataFrame, path: Path, title: str, note: str | None = None,
                     ri_band: pd.DataFrame | None = None) -> Path:
    fig, ax = plt.subplots(figsize=(9.5, 4.2))
    if ri_band is not None:  # one bar per bin: the bins are discrete, so no area between them
        ax.bar(ri_band["mid"], ri_band["hi"] - ri_band["lo"], bottom=ri_band["lo"], width=2.6, color=SEQ[0],
               zorder=0, label="Placebo commodities: 5th–95th percentile per bin")
    colors = {"pre": SERIES[0], "reference": TEXT2, "anticipation": SERIES[3], "post": SERIES[0]}
    for _, r in tab.iterrows():
        ax.plot([r["mid"], r["mid"]], [r["lower"], r["upper"]], color=colors[r["kind"]], lw=2, solid_capstyle="round")
        ax.plot(r["mid"], r["coef"], "o", color=colors[r["kind"]], ms=7, mec=SURFACE, mew=1.5)
    ax.axhline(0, color=TEXT2, lw=0.8)
    ax.axvline(-0.5, color=TEXT2, lw=0.9, ls="--")
    ax.set_xlabel("Weeks relative to 1 April 2025 (bin midpoints; 4-week bins)")
    ax.set_ylabel("Onion − comparison, log points")
    ax.set_title(title)
    if ri_band is not None:
        ax.legend(loc="lower left")
    return finish(fig, path, note=note)


def placebo_hist(placebos: np.ndarray, actual: float, path: Path, title: str, xlabel: str, note: str | None = None,
                 labels: list[str] | None = None) -> Path:
    fig, ax = plt.subplots(figsize=(9, 3.6))
    order = np.argsort(placebos)
    vals = np.asarray(placebos)[order]
    y = np.arange(len(vals))
    ax.barh(y, vals, color=NEUTRAL, height=0.7)
    ax.axvline(actual, color=TREATED, lw=2.2)
    ax.text(actual, len(vals) - 0.5, f"  onion: {actual:+.3f}", color=TEXT, va="top", fontsize=8.5)
    ax.axvline(0, color=TEXT2, lw=0.6)
    if labels is not None:
        ax.set_yticks(y, np.asarray(labels)[order], fontsize=7)
    else:
        ax.set_yticks([])
    ax.set_xlabel(xlabel)
    ax.set_title(title)
    fig.set_size_inches(9, max(3.6, 0.22 * len(vals) + 1))
    return finish(fig, path, note=note)


def forest(df: pd.DataFrame, path: Path, title: str, xlabel: str, note: str | None = None) -> Path:
    fig, ax = plt.subplots(figsize=(9, max(4, 0.32 * len(df) + 1)))
    y = np.arange(len(df))[::-1]
    for yi, (_, r) in zip(y, df.iterrows()):
        c = TREATED if r.get("is_main", False) else TEXT2
        if np.isfinite(r["lower"]) and np.isfinite(r["upper"]):
            ax.plot([r["lower"], r["upper"]], [yi, yi], color=c, lw=2, solid_capstyle="round")
        ax.plot(r["estimate"], yi, "o", color=c, ms=6.5, mec=SURFACE, mew=1.2)
    ax.axvline(0, color=TEXT2, lw=0.8)
    ax.set_yticks(y, df["label"], fontsize=8)
    ax.set_xlabel(xlabel)
    ax.set_title(title)
    return finish(fig, path, note=note)


def mc_size_plot(summ: pd.DataFrame, path: Path) -> Path:
    s = summ[summ.method.str.match(r"^(iid|cluster|ri_|wcr)") & ~summ.method.str.contains("coverage")].copy()
    piv = s.pivot(index="method", columns="tau", values="reject_rate_5pct")
    piv = piv.sort_values(0.0)
    fig, ax = plt.subplots(figsize=(9, 4.2))
    y = np.arange(len(piv))
    ax.barh(y + 0.18, piv[0.0], height=0.34, color=SERIES[0], label="Size: τ = 0 (should be ≈ 0.05)")
    ax.barh(y - 0.18, piv[0.1], height=0.34, color=SERIES[1], label="Power: τ = 0.10")
    ax.axvline(0.05, color=TEXT, lw=1, ls="--")
    for yi, (a, b) in enumerate(zip(piv[0.0], piv[0.1])):  # label values so zero-length bars stay visible
        ax.text(a + 0.01, yi + 0.18, f"{a:.2f}", va="center", fontsize=7.5, color=TEXT2)
        ax.text(b + 0.01, yi - 0.18, f"{b:.2f}", va="center", fontsize=7.5, color=TEXT2)
    ax.set_yticks(y, piv.index)
    ax.set_xlabel("Rejection rate at the 5% level (SIMULATED data)")
    ax.set_xlim(0, 1.08)
    ax.set_title("Monte Carlo: which inference methods keep their size with one treated commodity?")
    ax.legend(loc="lower right")
    return finish(fig, path, source="SIMULATED panels (one treated commodity, 22 controls, 30 markets, AR(1) commodity-week shocks); not real data.")


def event_study_compare(t2025: pd.DataFrame, t2026: pd.DataFrame, path: Path) -> Path:
    """Overlay the policy-year and placebo-year event studies (same calendar alignment)."""
    fig, ax = plt.subplots(figsize=(9.5, 4.2))
    for t, c, lab, off in [(t2025, SERIES[0], "2025: duty withdrawn 1 Apr", -0.35), (t2026, SERIES[1], "2026: placebo year (no duty change)", 0.35)]:
        ax.vlines(t["mid"] + off, t["lower"], t["upper"], color=c, lw=2)
        ax.plot(t["mid"] + off, t["coef"], "o", color=c, ms=6.5, mec=SURFACE, mew=1.2, label=lab)
    ax.axhline(0, color=TEXT2, lw=0.8)
    ax.axvline(-0.5, color=TEXT2, lw=0.9, ls="--")
    ax.set_xlabel("Weeks relative to the first week of April (4-week bins)")
    ax.set_ylabel("Onion − comparison, log points")
    ax.set_title("Is the April pattern seasonal? Policy year 2025 vs placebo year 2026")
    ax.legend(loc="lower left")
    return finish(fig, path, note="Same specification, bins and reference bin [-6,-3] in both years; 95% CIs from unit-clustered SEs.")
