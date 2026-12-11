# -*- coding: utf-8 -*-
"""Page 8 — Players: who bridged the eras, and how their role changed."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
import streamlit as st

from utils import charts_plotly as cp
from utils import config as C
from utils import data_loader as dl
from utils import filters, metrics as M, ui


ui.page_setup("Players", icon="👤")
sel = filters.Selection(dl.load_matches())
ui.page_header(
    "Page 8 · Players", "Who played under each manager?",
    "Explore players with recorded events in the selected matches, and compare "
    "the output of players who appear in both selected eras.")

if sel.matches.empty:
    ui.empty_state("No matches are available.")
    st.stop()

profiles = M.player_profiles(sel.events(), sel.matches)
if profiles.empty:
    ui.empty_state("No named player events in the current selection.")
    st.stop()

rosters = [set(profiles.loc[profiles["era"].eq(era), "player"]) for era in C.ERAS]
bridging = sorted(rosters[0] & rosters[1])

ui.section("Squad continuity", sel.describe())
ui.kpi_row([
    dict(label="Spain players in selection", value=profiles["player"].nunique(),
         decimals=0, accent=C.BRAND, sub="Players with at least one recorded event"),
    dict(label="Used by both managers", value=len(bridging), decimals=0, accent=C.SERIES[2]),
    dict(label="Luis Enrique only", value=len(rosters[0] - rosters[1]),
         decimals=0, accent=C.era_color(C.ERAS[0])),
    dict(label="Luis de la Fuente only", value=len(rosters[1] - rosters[0]),
         decimals=0, accent=C.era_color(C.ERAS[1])),
], per_row=4)
ui.section("One player, both managers",
           "Each rate is the average of the player’s match event counts scaled to 90 minutes "
           "using the full duration of each match in which they recorded an event. "
           "Individual playing time is unavailable.")
if not bridging:
    ui.empty_state("No player recorded events in both eras of this selection.")
else:
    player = st.selectbox("Player", bridging, key="pl_bridge_player")
    split = profiles[profiles["player"].eq(player)]
    cards = [
        dict(label=row.era, value=row.matches, decimals=0, unit=" matches",
             accent=C.era_color(row.era), sub="Matches with recorded events")
        for row in split.sort_values("era").itertuples()
    ]
    ui.kpi_row(cards, per_row=2)

    radar = M.player_radar(profiles, player)
    kind = st.radio("Chart type", ["Radar", "Pizza"], horizontal=True, key="pl_radar_kind")
    st.plotly_chart(
        cp.player_radar(radar, kind=kind.lower(), title=f"{player} — both eras",
                        subtitle="Percentile among Spain players in each selected era"),
        width="stretch", config={"displayModeBar": False})
    display = radar[["era", "label", "value", "percentile"]].round(2)
    display.columns = ["Manager", "Metric", "Per 90 match minutes", "Percentile"]
    ui.table_view(display, f"Show {player}’s radar numbers")

if not sel.both_eras:
    roster = profiles[["player", "matches"]].sort_values(["matches", "player"], ascending=[False, True])
    ui.table_view(roster.rename(columns={"player": "Player", "matches": "Matches with events"}),
                  "Show players in this selection")
ui.footer()
