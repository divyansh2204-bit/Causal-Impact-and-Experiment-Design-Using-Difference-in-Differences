import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from did_analysis.simulate import simulate_panel  # noqa: E402

RAW_DIR = ROOT / "data" / "raw"
needs_raw = pytest.mark.skipif(not any(RAW_DIR.glob("*.csv")), reason="raw Agmarknet files not present")


@pytest.fixture(scope="session")
def sim_panel():
    """Simulated panel (known tau = 0.10), anticipation weeks removed."""
    df = simulate_panel(tau=0.10, seed=11, anticipation_weeks=2)
    return df[df.period != "anticipation"].reset_index(drop=True)


@pytest.fixture()
def raw_rows():
    """A tiny raw-format frame mimicking Agmarknet columns."""
    return pd.DataFrame({
        "Arrival_Date": ["01/04/2025", "01/04/2025", "01/04/2025", "02/04/2025", "31/03/2025"],
        "Commodity": ["Onion", "Onion", "Onion", "Potato", "Onion"],
        "Commodity_Code": ["23", "23", "23", "24", "23"],
        "District": ["Nashik"] * 5,
        "Grade": ["FAQ"] * 5,
        "Market": ["Nasik", "Nasik APMC", "Nasik", "Nasik", "APMC Nasik "],
        "Max_Price": ["1500", "1500", "1600", "1200", "917588483"],
        "Min_Price": ["1000", "1000", "1000", "800", "917588483"],
        "Modal_Price": ["1300", "1300", "1400", "1000", "917588483"],
        "State": ["Maharashtra"] * 5,
        "Variety": ["Red"] * 5,
        "source_file": ["t.csv"] * 5,
        "source_row": range(2, 7),
    })


@pytest.fixture()
def alias_table():
    return pd.DataFrame({
        "district": ["Nashik"] * 3,
        "raw_market": ["Nasik", "Nasik APMC", "APMC Nasik "],
        "canonical_market": ["Nasik"] * 3,
        "merge_status": ["identity", "merged_certain", "merged_certain"],
        "market_type": ["APMC"] * 3,
    })


@pytest.fixture()
def commodity_table():
    return pd.DataFrame({
        "commodity_code": [23, 24],
        "canonical_name": ["Onion", "Potato"],
        "group": ["vegetable", "vegetable"],
        "unit_basis": ["rs_per_quintal", "rs_per_quintal"],
        "comparison_eligible": [False, True],
    })
