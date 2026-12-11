# -*- coding: utf-8 -*-
"""Page 1 — Overview: the era comparison in full."""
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


ui.page_setup("Overview", icon="📊")
sel = filters.Selection(dl.load_matches())
matches = sel.matches
ui.page_header(
    "Page 1 · Overview", "The comparison, end to end",
    f"Compare results and match averages. {matches['extra_time'].sum()} of the "
    f"{len(matches)} selected matches went to extra time. "
    "Per-90 figures use each match’s recorded duration.")

if matches.empty:
    ui.empty_state("No matches are available.")
    st.stop()

team_stats = sel.team_stats
HEADLINE = ["possession_pass_share", "passes_per90", "pass_completion",
            "progressive_passes_per90", "passes_into_final_third_per90",
            "shots_per90", "shots_on_target_per90", "npxg_model_per90", "npxg_per_shot",
            "goals_for_per90", "tackles_won_per90", "interceptions_per90",
            "clearances_per90", "ball_recoveries_per90"]
comparison = M.era_comparison(team_stats, HEADLINE)
by_metric = comparison.set_index("metric")
era = sel.single_era or C.ERAS[1]
record = M.record(matches)

ui.section("Headline — " + era, sel.describe())
ui.kpi_row([
    dict(label="Selection record", value=M.record_text(record), accent=C.BRAND,
         sub=f"{record['matches']} matches · {record['win_pct']:.0f}% wins · "
             f"{record['ppm']:.2f} points per match"),
    *[ui.metric_card(by_metric, metric, era, compare=sel.both_eras)
      for metric in ("possession_pass_share", "passes_per90", "pass_completion",
                     "shots_per90", "shots_on_target_per90", "npxg_model_per90",
                     "npxg_per_shot")],
], per_row=4)

if sel.both_eras:
    ui.notice(M.style_summary(comparison), label="Possession and pass volume")
    ui.notice(M.sample_note(matches), kind="caution", label="Before reading the changes")

if sel.both_eras:
    ui.section("Metric by metric",
               "Each row has its own scale. The labels show the values in their original units.")
    ui.era_legend()
    tab_bars, tab_change = st.tabs(["Side by side", "Size of the change"])
    with tab_bars:
        st.plotly_chart(cp.era_comparison_bars(comparison, height=760),
                        width="stretch", config={"displayModeBar": False})
    with tab_change:
        st.plotly_chart(
            cp.change_lollipop(comparison,
                               subtitle="Rates change in percentage points. "
                                        "Other metrics use relative percentages."),
            width="stretch", config={"displayModeBar": False})
    display = comparison[["label", *C.ERAS, "change", "change_unit", "unit",
                          "matches_enrique", "matches_fuente"]].copy()
    display.columns = ["Metric", *C.ERAS, "Change", "Change unit", "Unit",
                       "Enrique matches", "De la Fuente matches"]
    ui.table_view(display.round(3), "Show the numbers behind these charts")

ui.section("Match by match",
           "Each dashed line shows an era’s mean for the selected metric.")
TRENDABLE = [metric for metric in HEADLINE if metric != "npxg_per_shot"]
metric = st.selectbox("Metric", TRENDABLE, format_func=M.label_of, key="ov_trend_metric")
timeline = M.match_timeline(team_stats)
st.plotly_chart(cp.match_trend(timeline, metric, label=M.label_of(metric),
                              unit=M.unit_of(metric), decimals=M.decimals_of(metric)),
                width="stretch", config={"displayModeBar": False})

left, right = st.columns(2, gap="medium")
with left:
    st.plotly_chart(
        cp.era_distribution(team_stats, metric, label=M.label_of(metric),
                            unit=M.unit_of(metric), decimals=M.decimals_of(metric),
                            title="Spread across matches"),
        width="stretch", config={"displayModeBar": False})
with right:
    profile = M.tournament_profile(team_stats, [metric])
    st.plotly_chart(
        cp.tournament_trend(profile, metric, label=M.label_of(metric),
                            unit=M.unit_of(metric), decimals=M.decimals_of(metric),
                            title="By tournament"),
        width="stretch", config={"displayModeBar": False})

ui.section("Every match in the selection",
           "Scores and results are recorded before shootouts. Shootout scores are shown separately.")
for named_era in sel.eras:
    st.caption(named_era)
    ui.form_string(matches[matches["era"].eq(named_era)])
table = M.with_scorelines(matches)[["date", "tournament_label", "round", "opponent",
                                   "scoreline", "result", "extra_time", "penalty_score", "venue"]].copy()
table["date"] = table["date"].dt.strftime("%d %b %Y")
table.columns = ["Date", "Tournament", "Round", "Opponent", "Spain – Opp",
                 "Result", "Extra time", "Shootout", "Venue"]
st.dataframe(table, width="stretch", hide_index=True, height=420)
ui.footer()
