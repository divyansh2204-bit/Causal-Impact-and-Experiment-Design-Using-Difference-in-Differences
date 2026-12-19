"""Read-only loaders for the committed data, results and configuration.

Every path is resolved from the repository root, so the app works no matter which
directory Streamlit is started from. Nothing here writes to disk.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from did_analysis.config import EventWindow, get_event, load_config  # noqa: E402

PROCESSED = ROOT / "data" / "processed"
TABLES = ROOT / "results" / "tables"
SIMULATION = ROOT / "results" / "simulation"
SUMMARY = ROOT / "results" / "summary.json"
CONFIG = ROOT / "configs" / "config.yaml"
COMMODITIES = ROOT / "configs" / "commodities.csv"

REPO_URL = "https://github.com/divyansh2204-bit/Causal-Impact-and-Experiment-Design-Using-Difference-in-Differences"
RESULTS_DOC_URL = f"{REPO_URL}/blob/main/docs/RESULTS_INTERPRETATION.md"

# Dates that are not in configs/config.yaml, copied from README.md ("Result in one paragraph"):
# "Bangladesh stopping imports of Indian onion (2 Mar–about 17 Aug 2025)".
# tests/test_dashboard.py checks that README.md still contains this text.
BANGLADESH_TEXT = "2 Mar–about 17 Aug 2025"
BANGLADESH_START = pd.Timestamp("2025-03-02")
BANGLADESH_END_APPROX = pd.Timestamp("2025-08-17")

EVENT_KEYS = ("primary", "secondary", "placebo_year")


@st.cache_data(show_spinner=False)
def config() -> dict:
    """configs/config.yaml, parsed by the project's own loader."""
    return load_config(CONFIG)


def event(key: str) -> EventWindow:
    """One event window from the config (primary, secondary or placebo_year)."""
    return get_event(config(), key)


@st.cache_data(show_spinner=False)
def event_panel(key: str) -> pd.DataFrame:
    """Committed event panel, read exactly as scripts/run_analysis.py reads it."""
    ev = event(key)
    return pd.read_csv(PROCESSED / f"event_panel_{ev.name}.csv.gz", parse_dates=["week"])


@st.cache_data(show_spinner=False)
def weekly_panel() -> pd.DataFrame:
    """Committed commodity x market x week panel (all districts)."""
    return pd.read_csv(PROCESSED / "weekly_panel.csv.gz", parse_dates=["week"])


@st.cache_data(show_spinner=False)
def commodities() -> pd.DataFrame:
    c = pd.read_csv(COMMODITIES)
    c["comparison_eligible"] = c["comparison_eligible"].astype(bool)
    return c


@st.cache_data(show_spinner=False)
def table(name: str) -> pd.DataFrame:
    """A committed results table, results/tables/<name>.csv."""
    return pd.read_csv(TABLES / f"{name}.csv")


@st.cache_data(show_spinner=False)
def summary() -> dict:
    """results/summary.json."""
    return json.loads(SUMMARY.read_text())


@st.cache_data(show_spinner=False)
def monte_carlo() -> pd.DataFrame:
    """results/simulation/monte_carlo_inference.csv (SIMULATED data)."""
    return pd.read_csv(SIMULATION / "monte_carlo_inference.csv")


def commodity_names() -> dict[int, str]:
    c = commodities()
    return dict(zip(c.commodity_code.astype(int), c.canonical_name))
