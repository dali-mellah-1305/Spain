# -*- coding: utf-8 -*-
"""Page 7 — Final Third: entries, box access, and pass-versus-carry progression."""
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

ui.page_setup("Final Third", icon="📐")
sel = filters.Selection(dl.load_matches())

ui.page_header(
    "Page 7 · Final third", "How Spain reaches dangerous areas",
    "Compare completed entries into the final third and box. The progression "
    "section uses matches with both passing and carry data.")

passes = sel.events("pass")
team_stats = sel.team_stats
both = sel.both_eras

if passes.empty:
    ui.empty_state("No passes are available.")
    st.stop()

# --------------------------------------------------------------------------- #
# Entry volume
# --------------------------------------------------------------------------- #

ENTRY_METRICS = ["passes_into_final_third_per90", "passes_into_box_per90",
                 "progressive_passes_per90", "progressive_carries_per90",
                 "key_passes_per90", "crosses_per90", "shots_per90"]
comparison = M.era_comparison(team_stats, ENTRY_METRICS)
by_metric = comparison.set_index("metric")


def card(metric: str, sub: str = "") -> dict:
    return ui.metric_card(by_metric, metric, sel.single_era or C.ERAS[1],
                          sub=sub, compare=both)


entries = passes[passes["into_final_third"]]
box_entries = passes[passes["into_box"]]

ui.section("Getting there", sel.describe())
ui.kpi_row([
    dict(label="Final-third entries", value=len(entries), decimals=0,
         accent=C.BRAND,
         sub=f"Completed passes ending in the final third, having started "
             f"outside it · {len(box_entries):,} reached the box"),
    card("passes_into_final_third_per90", "Entries per 90"),
    card("passes_into_box_per90", "Box entries per 90"),
    card("key_passes_per90", "Passes that led directly to a shot"),
], per_row=4)
st.markdown("")
ui.kpi_row([
    card("progressive_passes_per90", "Passes cutting ≥25% off the distance to goal"),
    card("progressive_carries_per90"),
    card("crosses_per90", "Corners excluded"),
    card("shots_per90", "What the entries produced"),
], per_row=4)

# --------------------------------------------------------------------------- #
# Where entries land
# --------------------------------------------------------------------------- #

ui.section("Where the ball enters",
           "Each dot is where a completed entry pass ended; the comet tail shows "
           "where it came from. This is about the landing zone, which an arrow "
           "from every origin would bury.")

zone = st.radio("Entry into", ["Final third", "Penalty area"], horizontal=True,
                key="ft_zone")
zone_key = "penalty_area" if zone == "Penalty area" else "final_third"

if both:
    left, right = st.columns(2, gap="large")
    for column, era in zip((left, right), C.ERAS):
        era_passes = passes[passes["era"] == era]
        with column:
            cm.show(cm.entry_map(
                era_passes, era=era, zone=zone_key, title=era,
                figsize=(7.0, 4.9)))
else:
    era = sel.single_era
    cm.show(cm.entry_map(passes, era=era, zone=zone_key,
                           title=f"{era} — {zone.lower()} entries"))

# Which flank, and how high up
target = entries if zone_key == "final_third" else box_entries
if not target.empty:
    flank = pd.cut(target["end_y"], [-0.01, 80/3, 160/3, 80],
                   labels=["Left flank", "Central", "Right flank"])
    flanks = (target.assign(flank=flank)
              .groupby(["era", "flank"], observed=True).size()
              .rename("entries").reset_index())
    if both and not flanks.empty:
        st.plotly_chart(
            cp.stacked_share(flanks, category="flank", value="entries",
                             group="era",
                             title=f"Which channel the {zone.lower()} entries used",
                             subtitle="Share of each era’s selected entries", height=230),
            width="stretch", config={"displayModeBar": False})
        pivot = flanks.pivot_table(index="era", columns="flank", values="entries",
                                   observed=True).reset_index()
        ui.table_view(pivot, "Show entry counts by channel")

# --------------------------------------------------------------------------- #
# Pass or carry?
# --------------------------------------------------------------------------- #

ui.section("Passed forward, or carried forward?",
           "Rates use the same matches for passes and carries in each era.")

carries = sel.events("carry")
covered = team_stats[team_stats["carries"].notna()]
if covered.empty:
    ui.empty_state("No selected match has carry data.")
else:
    by_era = covered.groupby("era").agg(
        matches=("match_id", "size"),
        passes=("progressive_passes_per90", "mean"),
        carries=("progressive_carries_per90", "mean"),
    ).reset_index()
    tidy = by_era.rename(columns={"passes": "Progressive passes", "carries": "Progressive carries"})
    tidy = tidy.melt(id_vars=["era", "matches"], var_name="kind", value_name="per90")
    left, right = st.columns(2, gap="medium")
    with left:
        st.plotly_chart(
            cp.stacked_share(tidy, category="kind", value="per90", group="era",
                             title="Progressive passes and carries",
                             subtitle="Share of each era’s combined per-90 rates", height=230),
            width="stretch", config={"displayModeBar": False})
    with right:
        display = tidy[["era", "kind", "per90", "matches"]].round(1)
        display.columns = ["Era", "Type", "Per 90", "Matches"]
        st.dataframe(display, width="stretch", hide_index=True)

    progressive_carries = carries[carries["is_progressive"]]
    if by_era["era"].nunique() == 2 and not progressive_carries.empty:
        cm.show(cm.progression_comparison(
            progressive_carries[progressive_carries["era"] == C.ERAS[0]],
            progressive_carries[progressive_carries["era"] == C.ERAS[1]],
            left_title=f"{C.ERAS[0]} — progressive carries",
            right_title=f"{C.ERAS[1]} — progressive carries"))
    elif not progressive_carries.empty:
        cm.show(cm.event_heatmap(progressive_carries, era=by_era["era"].iloc[0],
                                   title="Progressive carry origins"))

    distance = ((carries["end_x"] - carries["x"]).pow(2)
                + (carries["end_y"] - carries["y"]).pow(2)).pow(0.5)
    carriers = (carries.assign(distance=distance).groupby("player", observed=True)
                .agg(carries=("is_progressive", "size"),
                     progressive=("is_progressive", "sum"),
                     distance=("distance", "mean")).reset_index())
    if not carriers.empty:
        top = carriers.nlargest(12, "progressive")
        st.plotly_chart(
            cp.horizontal_ranking(
                top.sort_values("progressive", ascending=False),
                label_col="player", value_col="progressive", decimals=0,
                title="Most progressive carries in the selection"),
            width="stretch", config={"displayModeBar": False})
        display = carriers.sort_values("progressive", ascending=False).round(2)
        display.columns = ["Player", "Carries", "Progressive carries",
                           "Mean distance (pitch units)"]
        ui.table_view(display, "Show every carrier")

# --------------------------------------------------------------------------- #
# Entry to shot
# --------------------------------------------------------------------------- #

ui.section("From entry to shot",
           "How many entries it took per shot. A lower number means Spain turned "
           "final-third access into attempts more directly.")

rows = []
for era, subset in team_stats.groupby("era", sort=False):
    final_third = subset["passes_into_final_third"].sum()
    box = subset["passes_into_box"].sum()
    n_shots = subset["shots"].sum()
    rows.append({
        "Era": era, "Final-third entries": int(final_third),
        "Box entries": int(box), "Shots": int(n_shots),
        "Entries per shot": round(final_third / n_shots, 2) if n_shots else None,
        "Box entries per shot": round(box / n_shots, 2) if n_shots else None,
    })
efficiency = pd.DataFrame(rows)
if not efficiency.empty:
    left, right = st.columns([1, 1.2], gap="medium")
    with left:
        plot = efficiency.dropna(subset=["Entries per shot"]).rename(
            columns={"Entries per shot": "value"})
        if not plot.empty:
            st.plotly_chart(
                cp.horizontal_ranking(
                    plot.assign(era=plot["Era"]), label_col="Era",
                    value_col="value", color_col="era", decimals=2,
                    title="Final-third entries per shot",
                    subtitle="Lower means access converted into attempts more "
                             "directly", height=200),
                width="stretch", config={"displayModeBar": False})
    with right:
        st.dataframe(efficiency, width="stretch", hide_index=True)

ui.footer()
