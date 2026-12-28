# -*- coding: utf-8 -*-
"""Page 6 — Pass share: Spain's share of both teams' attempted passes."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
import streamlit as st

from utils import charts_mplsoccer as cm
from utils import charts_plotly as cp
from utils import config as C, data_loader as dl
from utils import filters, metrics as M, ui


ui.page_setup("Pass share", icon="⏱️")
sel = filters.Selection(dl.load_matches())
ui.page_header(
    "Page 6 · Pass share", "Spain’s share of the passes",
    "Compare Spain’s share of attempted passes across match selections and see "
    "how it relates to shooting, progression and goals.")

if sel.matches.empty:
    ui.empty_state("No matches are available.")
    st.stop()

stats = sel.team_stats
both = sel.both_eras
metrics = ["pass_share", "passes_per90", "shots_per90"]
comparison = M.era_comparison(stats, metrics)
headline = comparison.set_index("metric")
era = sel.single_era or C.ERAS[1]
opponents = stats[stats["era"].eq(era)]

ui.section("Pass share profile", sel.describe())
ui.kpi_row([
    ui.metric_card(headline, "pass_share", era, compare=both),
    ui.metric_card(headline, "passes_per90", era, compare=both),
    dict(label="Opponent passes", value=(opponents["opp_passes"] * 90 / opponents["minutes"]).mean(),
         decimals=0, unit="/90", accent=C.era_color(era), sub=f"Against {era}"),
    ui.metric_card(headline, "shots_per90", era, compare=both),
], per_row=4)
ui.notice(C.NOTE_PASS_SHARE, label="How pass share is measured")
if both:
    ui.notice(M.style_summary(comparison), label="Pass share and pass volume")

ui.section("Pass share match by match",
           "Each match is shown in date order and in the distribution for its era.")
left, right = st.columns([1.4, 1], gap="large")
with left:
    st.plotly_chart(
        cp.match_trend(M.match_timeline(stats), "pass_share",
                       label=M.label_of("pass_share"), unit="%", decimals=1,
                       title="Pass share across the selection"),
        width="stretch", config={"displayModeBar": False})
with right:
    st.plotly_chart(
        cp.era_distribution(stats, "pass_share",
                            label=M.label_of("pass_share"), unit="%",
                            decimals=1, title="Spread by era"),
        width="stretch", config={"displayModeBar": False})

display = stats[["date", "tournament_label", "opponent", "pass_share",
                 "passes", "opp_passes", "pass_completion"]].copy()
display["date"] = display["date"].dt.strftime("%d %b %Y")
display.columns = ["Date", "Tournament", "Opponent", "Pass share %", "Spain passes",
                   "Opponent passes", "Pass completion %"]
ui.table_view(display.round(1), "Show pass share per match")

ui.section("How pass share relates to other metrics",
           "Each point shows Spain’s pass share and the selected metric for one match.")
outcome = st.selectbox(
    "Compare pass share against",
    ["shots_per90", "npxg_model_per90", "goals_for_per90", "passes_into_final_third_per90",
     "progressive_passes_per90", "shots_on_target_per90"],
    format_func=M.label_of, key="poss_outcome")
st.plotly_chart(
    cp.pass_share_vs_metric(stats, outcome, label=M.label_of(outcome),
                            unit=M.unit_of(outcome),
                            title=f"Pass share against {M.label_of(outcome).lower()}",
                            subtitle="Each point is one match"),
    width="stretch", config={"displayModeBar": False})

correlations = []
for named_era in sel.eras:
    subset = stats[stats["era"].eq(named_era)]
    if len(subset) > 2 and subset[["pass_share", outcome]].nunique().min() > 1:
        correlations.append({
            "Era": named_era, "Matches": len(subset),
            "Correlation with pass share":
                round(subset["pass_share"].corr(subset[outcome]), 3),
        })
if correlations:
    ui.table_view(pd.DataFrame(correlations), "Show the correlations")
    ui.notice(M.sample_note(sel.matches), kind="caution", label="On these correlations")

ui.section("Where Spain played",
           "Passes and selected defensive events mapped as a share of each era’s events.")
events = sel.events()
touches = events[events["event_type"].isin(
    ["pass", "tackle", "interception", "clearance", "ball_recovery"])]
if both:
    cm.show(cm.heatmap_pair(
        touches[touches["era"].eq(C.ERAS[0])], touches[touches["era"].eq(C.ERAS[1])],
        left_title=C.ERAS[0], right_title=C.ERAS[1],
        left_era=C.ERAS[0], right_era=C.ERAS[1]))
else:
    cm.show(cm.event_heatmap(touches, era=era, title=f"{era} — pass and defensive event locations",
                              note=f"{len(touches):,} events"))
zones = M.zone_grid(touches, nx=6, ny=3)
display = zones[["x_from", "x_to", "y_from", "y_to", "events", "share"]].round(1)
display.columns = ["x from", "x to", "y from", "y to", "Events", "Share %"]
ui.table_view(display, "Show the zone grid behind the heatmap")
ui.footer()
