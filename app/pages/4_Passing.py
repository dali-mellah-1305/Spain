# -*- coding: utf-8 -*-
"""Page 4 — Passing: volume, completion, and progression."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
import streamlit as st

from utils import charts_mplsoccer as cm
from utils import charts_plotly as cp
from utils import config as C
from utils import data_loader as dl
from utils import filters, metrics as M, ui

ui.page_setup("Passing", icon="🎯")
sel = filters.Selection(dl.load_matches())

team_stats = sel.team_stats
passes = M.pass_origins(sel.events("pass"))
ui.page_header(
    "Page 4 · Passing", "Pass volume, completion and progression",
    "Compare how often Spain passed, how many passes it completed and where "
    "those passes moved the ball.")

if passes.empty:
    ui.empty_state("No passes are available.")
    st.stop()

# --------------------------------------------------------------------------- #
# Volume and completion
# --------------------------------------------------------------------------- #

PASS_METRICS = ["passes_per90", "passes_completed_per90", "pass_completion",
                "progressive_passes_per90", "key_passes_per90", "crosses_per90",
                "passes_into_final_third_per90", "passes_into_box_per90"]

comparison = M.era_comparison(team_stats, PASS_METRICS)
by_metric = comparison.set_index("metric")
both = sel.both_eras


def card(metric: str, sub: str = "") -> dict:
    return ui.metric_card(by_metric, metric, sel.single_era or C.ERAS[1],
                          sub=sub, compare=both)


ui.section("Passing profile", sel.describe())
ui.kpi_row([
    dict(label="Passes in selection", value=len(passes), decimals=0,
         accent=C.BRAND,
         sub=f"{passes['outcome_success'].sum():,} completed across the selection"),
    card("passes_per90", "Attempts per 90 minutes"),
    card("pass_completion", "Share completed"),
    card("progressive_passes_per90", "Passes cutting ≥25% off the distance to goal"),
], per_row=4)
st.markdown("")
ui.kpi_row([
    card("passes_into_final_third_per90", "Completed entries, started outside it"),
    card("passes_into_box_per90", "Completed entries into the box"),
    card("key_passes_per90", "Passes that directly led to a shot"),
    card("crosses_per90", "Crosses excluding corners"),
], per_row=4)

st.markdown("")
if both:
    ui.notice(M.style_summary(M.era_comparison(
        team_stats, ["possession_pass_share", "passes_per90"])),
        label="Possession and pass volume")

# --------------------------------------------------------------------------- #
# Comparison chart
# --------------------------------------------------------------------------- #

if both:
    ui.era_legend()
    tab_bars, tab_change, tab_trend = st.tabs(
        ["Side by side", "Size of the change", "Match by match"])
    with tab_bars:
        st.plotly_chart(cp.era_comparison_bars(comparison),
                        width="stretch",
                        config={"displayModeBar": False})
    with tab_change:
        st.plotly_chart(
            cp.change_lollipop(comparison,
                               subtitle="Completion changes in points. Volumes change in percent."),
            width="stretch", config={"displayModeBar": False})
    with tab_trend:
        metric = st.selectbox("Metric", PASS_METRICS, format_func=M.label_of,
                              key="pass_trend_metric")
        st.plotly_chart(
            cp.match_trend(M.match_timeline(team_stats), metric,
                           label=M.label_of(metric), unit=M.unit_of(metric),
                           decimals=M.decimals_of(metric)),
            width="stretch", config={"displayModeBar": False})

    display = comparison[["label", C.ERAS[0], C.ERAS[1], "change", "change_unit"]].copy()
    display.columns = ["Metric", "Luis Enrique", "Luis de la Fuente", "Change", "Change unit"]
    ui.table_view(display.round(2))

# --------------------------------------------------------------------------- #
# Where the passes start
# --------------------------------------------------------------------------- #

ui.section("Where the passes start",
           "Each panel is a share of that era's own passes, so two eras with very "
           "different pass volumes are comparable cell by cell.")

if both:
    cm.show(cm.heatmap_pair(
        passes[passes["era"] == C.ERAS[0]], passes[passes["era"] == C.ERAS[1]],
        left_title=C.ERAS[0], right_title=C.ERAS[1],
        left_era=C.ERAS[0], right_era=C.ERAS[1],
        note="Share of the selected passes in each era."))
else:
    era = sel.single_era
    cm.show(cm.event_heatmap(passes, era=era, title=f"{era} — pass origins",
                               note=f"{len(passes):,} passes"))

thirds = (passes.groupby(["era", "pitch_third"], observed=True).size()
          .rename("passes").reset_index())
if not thirds.empty and both:
    st.plotly_chart(
        cp.stacked_share(thirds, category="pitch_third", value="passes",
                         group="era",
                         title="Share of passes by the third they start in",
                         subtitle="Normalised within each era, so the bars "
                                  "compare distribution rather than volume",
                         height=230),
        width="stretch", config={"displayModeBar": False})
    pivot = thirds.pivot_table(index="era", columns="pitch_third", values="passes",
                               observed=True).reset_index()
    ui.table_view(pivot, "Show pass counts by pitch third")

# --------------------------------------------------------------------------- #
# Progression
# --------------------------------------------------------------------------- #

ui.section("Where progressive passes start",
           "Passes that cut at least 25% off the distance to goal. Both panels "
           "are shares of that era's own progressive passes.")

progressive = passes[passes["is_progressive"]]
if both and not progressive.empty:
    cm.show(cm.progression_comparison(
        progressive[progressive["era"] == C.ERAS[0]],
        progressive[progressive["era"] == C.ERAS[1]],
        left_title=f"{C.ERAS[0]} — {len(progressive[progressive['era'] == C.ERAS[0]]):,} progressive passes",
        right_title=f"{C.ERAS[1]} — {len(progressive[progressive['era'] == C.ERAS[1]]):,} progressive passes"))
elif not progressive.empty:
    cm.show(cm.event_heatmap(progressive, era=sel.single_era,
                               title="Progressive pass origins"))

left, right = st.columns(2, gap="medium")
with left:
    rates = (passes.groupby("era", observed=True)
             .agg(passes=("is_progressive", "size"),
                  progressive=("is_progressive", "sum")).reset_index())
    rates["share"] = rates["progressive"] / rates["passes"] * 100
    if not rates.empty:
        st.plotly_chart(
            cp.horizontal_ranking(
                rates, label_col="era", value_col="share", color_col="era",
                unit="%", decimals=1,
                title="Progressive share of all passes",
                subtitle="What proportion of passes carried the ball forward",
                height=200),
            width="stretch", config={"displayModeBar": False})
        ui.table_view(rates.round(1), "Show progressive-pass counts")
with right:
    phase = passes["is_set_piece"].map({True: "Set piece", False: "Open play"})
    types = (passes.assign(phase=phase).groupby(["era", "phase"]).size()
             .rename("passes").reset_index())
    if not types.empty:
        st.plotly_chart(
            cp.stacked_share(types, category="phase", value="passes", group="era",
                             title="Passes by phase of play",
                             subtitle="Share of selected passes", height=200),
            width="stretch", config={"displayModeBar": False})

# --------------------------------------------------------------------------- #
# Pass arrows
# --------------------------------------------------------------------------- #

ui.section("Pass map",
           "Individual passes as arrows. Above a few hundred the pitch fills "
           "solid, so a large selection is sampled evenly and the caption says "
           "by how much — the heatmaps above are the better view at scale.")

all_matches = M.with_scorelines(sel.matches)
match_labels = {row.match_id: f"{row.opponent} · {row.tournament_label} · {row.scoreline}"
                for row in all_matches.itertuples()}
featured = all_matches.groupby("tournament", sort=False).tail(1)["match_id"].tolist()

filter_col, chart_col = st.columns([1, 3], gap="large")
with filter_col:
    selected_match_ids = st.multiselect("Matches", list(match_labels), default=featured,
                                        format_func=match_labels.get, key="pass_map_matches")
    subset_choice = st.radio(
        "Show", ["All passes", "Progressive only", "Into the final third",
                 "Into the box", "Key passes", "Crosses"], key="pass_map_subset")
    show_incomplete = st.checkbox("Include incomplete passes", value=True,
                                  key="pass_map_incomplete")

with chart_col:
    if not selected_match_ids:
        ui.empty_state("Select at least one match.",
                       "Choose a Spain match from the list to show its pass map.")
    for map_match in selected_match_ids:
        map_passes = passes[passes["match_id"] == map_match]
        map_row = all_matches[all_matches["match_id"] == map_match].iloc[0]
        subset = {
            "All passes": map_passes,
            "Progressive only": map_passes[map_passes["is_progressive"]],
            "Into the final third": map_passes[map_passes["into_final_third"]],
            "Into the box": map_passes[map_passes["into_box"]],
            "Key passes": map_passes[map_passes["is_key_pass"]],
            "Crosses": map_passes[map_passes["is_cross"]],
        }[subset_choice]
        cm.show(cm.pass_map(
            subset, era=map_row["era"],
            title=f"Spain vs {map_row['opponent']} — {subset_choice.lower()}",
            note=f"{C.tournament_label(map_row['tournament'])} {map_row['round']} · "
                 f"{map_row['scoreline']}",
            show_incomplete=show_incomplete, figsize=(8.4, 5.4)))

        passers = (map_passes.groupby("player", observed=True)
                   .agg(passes=("outcome_success", "size"),
                        completed=("outcome_success", "sum"),
                        progressive=("is_progressive", "sum"),
                        into_final_third=("into_final_third", "sum"),
                        key_passes=("is_key_pass", "sum")).reset_index())
        if not passers.empty:
            passers["pass %"] = (passers["completed"] / passers["passes"] * 100).round(1)
            passers = passers.sort_values("passes", ascending=False)
            passers.columns = ["Player", "Passes", "Completed", "Progressive",
                               "Into final third", "Key passes", "Pass %"]
            ui.table_view(passers, f"Show every passer — Spain vs {map_row['opponent']}")

ui.footer()
