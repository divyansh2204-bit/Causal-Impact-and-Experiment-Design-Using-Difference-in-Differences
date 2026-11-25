import numpy as np
import pandas as pd
import pytest

from did_analysis import panel
from did_analysis.config import EventWindow, get_event, load_config

EV = EventWindow(
    name="t", description="", announcement_date=pd.Timestamp("2025-03-22"),
    effective_date=pd.Timestamp("2025-04-01"), event_week=pd.Timestamp("2025-03-31"),
    pre_start=pd.Timestamp("2025-02-24"), pre_end=pd.Timestamp("2025-03-16"),
    anticipation_weeks=(pd.Timestamp("2025-03-17"), pd.Timestamp("2025-03-24")),
    post_end=pd.Timestamp("2025-04-20"),
)


def _records():
    dates = pd.date_range("2025-02-24", "2025-04-20", freq="D")
    rows = []
    for code, name in [(23, "Onion"), (24, "Potato")]:
        for mkt in ["A", "B", "C"]:
            for d in dates:
                for variety, bump in [("Red", 0), ("Local", 100)]:
                    rows.append(dict(commodity_code=code, commodity=name, district="D", market=mkt, date=d,
                                     modal_price=1000 + bump + (d.dayofweek * 10), min_price=900, max_price=1500,
                                     market_type="APMC"))
    return pd.DataFrame(rows)


def test_daily_prices_median_across_varieties():
    d = panel.daily_prices(_records())
    assert (d["n_reports"] == 2).all()
    first = d[(d.commodity_code == 23) & (d.market == "A")].iloc[0]
    assert first["modal_price"] == 1050  # median of 1000 and 1100 on a Monday


def test_daily_prices_refuses_missing_prices():
    r = _records()
    r.loc[0, "modal_price"] = np.nan
    with pytest.raises(ValueError, match="no imputation"):
        panel.daily_prices(r)


def test_weekly_panel_weeks_start_monday_and_use_median():
    w = panel.weekly_panel(panel.daily_prices(_records()))
    assert (w["week"].dt.dayofweek == 0).all()
    assert (w["n_days"] == 7).all()
    # daily values 1050 + 10*dow -> weekly median = 1080
    assert np.allclose(w["price"], 1080)
    assert np.allclose(w["log_price"], np.log(1080))
    assert w["unit_id"].nunique() == 6


def test_weekly_panel_does_not_fill_missing_weeks():
    r = _records()
    r = r[~((r.market == "A") & (r.date >= "2025-03-03") & (r.date <= "2025-03-09"))]
    w = panel.weekly_panel(panel.daily_prices(r))
    a = w[(w.market == "A") & (w.commodity_code == 23)]
    assert pd.Timestamp("2025-03-03") not in set(a.week)
    assert len(a) == len(w[(w.market == "B") & (w.commodity_code == 23)]) - 1


def test_treatment_and_time_indicators():
    w = panel.weekly_panel(panel.daily_prices(_records()))
    p = panel.add_time_indicators(panel.assign_treatment(w, 23), EV)
    assert set(p.loc[p.commodity_code == 23, "treated"]) == {1}
    assert set(p.loc[p.commodity_code == 24, "treated"]) == {0}
    assert p.loc[p.week == "2025-03-31", "event_time"].eq(0).all()
    assert p.loc[p.week == "2025-03-24", "period"].eq("anticipation").all()
    assert p.loc[p.week == "2025-03-10", "period"].eq("pre").all()
    assert p.loc[p.week == "2025-04-14", "post"].eq(1).all()
    assert p.loc[p.week == "2025-03-17", "post"].eq(0).all()
    assert (p["treat_post"] == p["treated"] * p["post"]).all()
    assert p.loc[p.week == "2025-02-24", "event_time"].eq(-5).all()


def test_eligibility_uses_coverage_rule():
    r = _records()
    # market C onion observed only in pre-period -> fails post coverage
    r = r[~((r.market == "C") & (r.commodity_code == 23) & (r.date >= "2025-03-31"))]
    w = panel.weekly_panel(panel.daily_prices(r))
    com = pd.DataFrame({"commodity_code": [23, 24], "comparison_eligible": [False, True]})
    ep, cov = panel.build_event_panel(w, com, EV, 23, min_cov=0.6, min_units=2)
    assert "23|D|C" not in set(ep.unit_id)
    assert cov.set_index("unit_id").loc["23|D|C", "post_coverage"] == 0
    ep3, _ = panel.build_event_panel(w, com, EV, 23, min_cov=0.6, min_units=3)
    assert 23 not in set(ep3.commodity_code)  # only two eligible onion units < 3


def test_event_time_bins_primary_layout():
    et = pd.Series(range(-28, 26))
    b = panel.event_time_bins(et, 4, (-6, -3), -28, 25)
    lab = dict(zip(et, b))
    assert lab[-28] == lab[-23] == "[-28,-23]"
    assert lab[-6] == lab[-3] == "[-6,-3]"
    assert lab[-2] == lab[-1] == "antic[-2,-1]"
    assert lab[0] == lab[3] == "[0,3]"
    assert lab[20] == lab[25] == "[20,25]"
    assert b.nunique() == 13
    with pytest.raises(ValueError):
        panel.event_time_bins(et, 4, (-7, -3), -28, 25)


def test_configured_events_are_valid():
    cfg = load_config()
    for k in ("primary", "secondary", "placebo_year"):
        ev = get_event(cfg, k)
        n_pre = len(pd.date_range(ev.pre_start, ev.pre_end, freq="W-MON"))
        n_post = len(pd.date_range(ev.event_week, ev.post_end, freq="W-MON"))
        assert n_pre == n_post
        # effective date lies in the event week or in the last (transition) week before it
        assert ev.anticipation_weeks[-1] <= ev.effective_date < ev.event_week + pd.Timedelta(days=7)
    with pytest.raises(ValueError):
        EventWindow.from_dict({"name": "x", "announcement_date": "2025-01-01", "effective_date": "2025-01-01",
                               "event_week": "2025-01-01", "pre_start": "2024-12-02", "pre_end": "2024-12-20",
                               "post_end": "2025-02-01"})  # event_week not a Monday
