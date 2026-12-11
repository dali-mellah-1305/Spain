# -*- coding: utf-8 -*-
"""Page 5 — Shooting: shot maps, xG, and the shot-quality question."""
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


ui.page_setup("Shooting", icon="🥅")
sel = filters.Selection(dl.load_matches())
matches = sel.matches
ui.page_header(
    "Page 5 · Shooting", "Shot volume and chance quality",
    "Compare attempts, shots on target and chance quality using the same xG model "
    "across both eras. The per-shot figure covers non-penalty attempts.")

if matches.empty:
    ui.empty_state("No matches are available.")
    st.stop()

shots = sel.events("shot")
team_stats = sel.team_stats
summary = M.shot_summary(matches)
metrics = ["shots_per90", "shots_on_target_per90", "goals_for_per90",
           "xg_model_per90", "npxg_model_per90", "npxg_per_shot", "shot_accuracy_pct"]
by_metric = M.era_comparison(team_stats, metrics).set_index("metric")
era = sel.single_era or C.ERAS[1]

ui.section("Shooting profile", sel.describe())
ui.kpi_row([
    dict(label="Shots in selection", value=summary["shots"], decimals=0,
         accent=C.BRAND, sub=f"{summary['on_target']} on target · {summary['goals']} goals from shots"),
    *[ui.metric_card(by_metric, metric, era, compare=sel.both_eras) for metric in metrics],
], per_row=4)

if sel.both_eras:
    attempts = by_metric.loc["shots_per90"]
    target = by_metric.loc["shots_on_target_per90"]
    quality = by_metric.loc["npxg_per_shot"]
    ui.notice(
        f"Shots per 90 {attempts[C.ERAS[0]]:.1f} → {attempts[C.ERAS[1]]:.1f}. "
        f"Shots on target per 90 {target[C.ERAS[0]]:.2f} → {target[C.ERAS[1]]:.2f}. "
        f"Non-penalty xG per shot {quality[C.ERAS[0]]:.3f} → {quality[C.ERAS[1]]:.3f}.",
        label="Volume and chance quality")

ui.section("Shot maps",
           "Marker size uses the common xG model. Filled markers are goals. "
           "Dashed outlines mark shots with model estimates only.")
view = st.radio("Split by", ["Tournament", "Era"], horizontal=True, key="shot_map_view")
group = view.lower()
if group == "tournament":
    cm.show(cm.shot_maps_by_group(shots, group, sel.tournaments,
                                  labels=C.TOURNAMENT_LABEL, era_of=C.TOURNAMENT_ERA))
else:
    cm.show(cm.shot_maps_by_group(shots, group, sel.eras, figsize=(9.5, 5.6)))
ui.table_view(M.shot_totals(matches, group), "Show the shot totals")

ui.section("Chances created against goals scored",
           "Cumulative model xG and goals from shots. Own goals are excluded from this comparison.")
timeline = M.match_timeline(matches)
st.plotly_chart(cp.xg_vs_goals(timeline), width="stretch", config={"displayModeBar": False})
display = timeline[["date", "tournament_label", "opponent", "goals_non_og",
                    "xg_model", "xg_statsbomb"]].copy()
display["date"] = display["date"].dt.strftime("%d %b %Y")
display["Goals − model xG"] = display["goals_non_og"] - display["xg_model"]
display.columns = ["Date", "Tournament", "Opponent", "Goals from shots", "Model xG",
                   "Official xG", "Goals − model xG"]
ui.table_view(display.round(2))

ui.section("What kind of shots")
left, right = st.columns(2, gap="medium")
with left:
    # Distances in the dataset’s own pitch units.
    distance = ((120 - shots["x"]).pow(2) + (40 - shots["y"]).pow(2)).pow(0.5)
    by_era = shots.assign(distance=distance).groupby("era")["distance"].mean().reset_index()
    if not by_era.empty:
        st.plotly_chart(
            cp.horizontal_ranking(by_era, label_col="era", value_col="distance", color_col="era",
                                  title="Average shot distance from goal",
                                  subtitle="Pitch units", height=200),
            width="stretch", config={"displayModeBar": False})
        ui.table_view(by_era.round(2), "Show shot distances")
with right:
    kinds = pd.Series("Other", index=shots.index)
    kinds.loc[shots["is_direct_free_kick"]] = "Direct free kick"
    kinds.loc[shots["is_penalty"]] = "Penalty"
    types = shots.assign(kind=kinds).groupby(["era", "kind"]).size().rename("shots").reset_index()
    if not types.empty:
        st.plotly_chart(cp.stacked_share(types, category="kind", value="shots", group="era",
                                         title="Shot types", height=200),
                        width="stretch", config={"displayModeBar": False})

outcomes = shots.groupby(["era", "shot_outcome"]).size().rename("shots").reset_index()
if not outcomes.empty:
    st.plotly_chart(cp.stacked_share(outcomes, category="shot_outcome", value="shots",
                                    group="era", title="Shot outcomes", height=230),
                    width="stretch", config={"displayModeBar": False})
    ui.table_view(outcomes.pivot(index="era", columns="shot_outcome", values="shots").fillna(0),
                  "Show outcome counts")

ui.section("Who shot")
shooters = shots.assign(goal=shots["shot_outcome"].eq("goal"))
totals = shooters.groupby("player").agg(
    shots=("goal", "size"), goals=("goal", "sum"), xg_model=("xg_model", "sum"),
)
non_penalties = shooters[~shooters["is_penalty"]].groupby("player")["xg_model"]
totals["npxg_per_shot"] = M.non_penalty_xg_per_shot(non_penalties.sum(), non_penalties.size())
totals = totals.reset_index()
if not totals.empty:
    top = totals.nlargest(12, "shots").sort_values("shots")
    st.plotly_chart(cp.horizontal_ranking(top, label_col="player", value_col="shots",
                                           decimals=0, title="Most shots in the selection"),
                    width="stretch", config={"displayModeBar": False})
    display = totals.sort_values("shots", ascending=False).round(3)
    display.columns = ["Player", "Shots", "Goals", "Model xG", "Non-penalty xG per shot"]
    ui.table_view(display, "Show every shooter")
ui.footer()
