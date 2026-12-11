"""Shared manager page, scoped to the manager’s tenure."""
import pandas as pd
import streamlit as st

from . import charts_mplsoccer as cm, charts_plotly as cp
from . import config as C, data_loader as dl, filters, metrics as M, ui

KPI_METRICS = ["possession_pass_share", "passes_per90", "pass_completion",
               "progressive_passes_per90", "passes_into_final_third_per90",
               "shots_per90", "shots_on_target_per90", "npxg_model_per90",
               "npxg_per_shot", "goals_for_per90", "tackles_won_per90",
               "clearances_per90"]


def render(era: str, *, page_no: int, key_prefix: str) -> None:
    selection = filters.Selection(dl.load_matches())
    sel = selection.for_era(era)
    matches = sel.matches
    color = C.era_color(era)
    tournaments = [code for code in C.TOURNAMENTS if C.TOURNAMENT_ERA[code] == era]
    rec = M.record(matches)
    lede = "Explore the selected matches from this tenure."
    if not matches.empty:
        shootouts = int(matches["shootout"].notna().sum())
        lede = (f"{rec['matches']} selected matches · {M.record_text(rec)} · "
                f"{rec['win_pct']:.0f}% wins · {shootouts} decided on penalties.")
    ui.page_header(f"Page {page_no} · {era}",
                   f"{era}: " + " and ".join(C.tournament_label(t) for t in tournaments),
                   lede)
    if matches.empty:
        ui.empty_state(f"No {era} matches are available.")
        return

    stats = sel.team_stats
    reference = M.era_comparison(selection.team_stats, KPI_METRICS).set_index("metric")
    other = next(name for name in C.ERAS if name != era)

    def card(metric: str, sub: str = "") -> dict:
        settings = ui.metric_card(reference, metric, era, sub=sub)
        if selection.both_eras:
            settings["delta_pct"] = M.change(reference.at[metric, other],
                                             reference.at[metric, era], metric)
            settings["delta_suffix"] = f" vs {C.ERA_SHORT[other]}"
        return settings

    ui.section("This tenure in numbers", sel.describe(), accent=color)
    ui.kpi_row([
        dict(label="Record", value=M.record_text(rec), accent=color,
             sub=f"{rec['gf']} scored · {rec['ga']} conceded · "
                 f"{rec['ppm']:.2f} points per match"),
        card("possession_pass_share", "Share of both teams’ attempted passes"),
        card("passes_per90", "Pass volume per 90 minutes"),
        card("pass_completion", "Share of passes completed"),
        card("progressive_passes_per90", "Completed open-play passes that reduce distance to goal"),
        card("shots_per90", "Attempts per 90"),
        card("npxg_model_per90", "Chances from non-penalty shots"),
        card("npxg_per_shot", "Average quality of non-penalty attempts"),
    ], per_row=4)

    ui.section("Tournament profile", accent=color)
    profile = M.tournament_profile(stats, KPI_METRICS)
    for col, row in zip(st.columns(len(profile), gap="medium"), profile.itertuples()):
        sub = matches[matches["tournament"].eq(row.tournament)]
        record = M.record(sub)
        with col:
            ui.kpi(row.label, M.record_text(record), accent=color,
                   sub=f"{record['matches']} matches · {record['gf']}–{record['ga']} on aggregate"
                       f"<br>{row.passes_per90:,.0f} passes/90 · {row.shots_per90:.1f} shots/90")
            ui.form_string(sub)

    trendable = [metric for metric in KPI_METRICS if metric != "npxg_per_shot"]
    metric = st.selectbox("Metric to trace across this tenure", trendable,
                          format_func=M.label_of, key=f"{key_prefix}_metric")
    timeline = M.match_timeline(stats)
    st.plotly_chart(
        cp.match_trend(timeline, metric, label=M.label_of(metric),
                       unit=M.unit_of(metric), decimals=M.decimals_of(metric),
                       title=f"{M.label_of(metric)} — every match in order",
                       subtitle="Dashed line is this tenure’s mean"),
        width="stretch", config={"displayModeBar": False})
    display = M.with_scorelines(timeline)[["date", "tournament_label", "opponent", "round",
                                         "scoreline", "result", "penalty_score", metric]].copy()
    display["date"] = display["date"].dt.strftime("%d %b %Y")
    display.columns = ["Date", "Tournament", "Opponent", "Round", "Score", "Result",
                       "Shootout", f"{M.label_of(metric)} {M.unit_of(metric)}"]
    ui.table_view(display.round(2))

    ui.section("Where the shots came from",
               "Marker size uses the common xG model. Filled markers are goals. "
               "Dashed outlines mark shots with model estimates only.", accent=color)
    shots = sel.events("shot")
    if not shots.empty:
        cm.show(cm.shot_maps_by_group(
            shots, "tournament", tournaments, labels=C.TOURNAMENT_LABEL,
            era_of=C.TOURNAMENT_ERA, figsize=(11.5, 5.4)))
    ui.table_view(M.shot_totals(matches, "tournament"), "Show the shot totals")

    ui.section("Where the ball was played",
               "Pass origins as a share of this tenure’s selected passes.", accent=color)
    passes = M.pass_origins(sel.events("pass"))
    left, right = st.columns([1.35, 1], gap="large")
    with left:
        cm.show(cm.event_heatmap(passes, era=era, title="Pass origins",
                                note=f"{len(passes):,} passes across {len(matches)} matches",
                                figsize=(7.6, 5.0)))
    with right:
        thirds = passes.groupby("pitch_third", observed=True).size().rename("passes").reset_index()
        if not thirds.empty:
            thirds["share"] = thirds["passes"] / thirds["passes"].sum() * 100
            st.plotly_chart(
                cp.horizontal_ranking(thirds.sort_values("share", ascending=False),
                                      label_col="pitch_third", value_col="share", unit="%",
                                      decimals=1, title="Share of passes by pitch third",
                                      height=260),
                width="stretch", config={"displayModeBar": False})
            ui.table_view(thirds.round(1), "Show pitch-third counts")

    ui.footer()
