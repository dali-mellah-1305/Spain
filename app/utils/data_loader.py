"""Read the two harmonised CSVs once per Streamlit cache lifetime."""
from pathlib import Path

import pandas as pd
import streamlit as st

DATA_DIR = Path(__file__).resolve().parents[2] / "Data" / "processed"
EVENT_FLAGS = (
    "is_spain", "outcome_success", "is_throw_in", "is_corner", "is_free_kick",
    "is_goal_kick", "is_kick_off", "is_set_piece", "is_cross", "is_key_pass",
    "is_assist", "is_progressive", "into_final_third", "into_box", "is_penalty",
    "is_header", "is_direct_free_kick",
)


@st.cache_data(show_spinner=False)
def load_matches() -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / "spain_matches.csv", parse_dates=["date"]).sort_values(
        "match_no", ignore_index=True
    )


@st.cache_data(show_spinner="Loading match events…")
def load_events() -> pd.DataFrame:
    return pd.read_csv(
        DATA_DIR / "spain_events.csv",
        parse_dates=["date"],
        dtype=dict.fromkeys(EVENT_FLAGS, "boolean"),
    )
