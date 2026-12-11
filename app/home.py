"""Landing page for the two-era comparison."""
import streamlit as st

from utils import config as C, data_loader as dl, filters, metrics as M, ui

ui.page_setup()
dataset = dl.load_matches()
sel = filters.Selection(dataset)
matches = sel.matches
tournaments = ", ".join(C.tournament_label(code) for code in C.TOURNAMENTS)
ui.page_header(
    "Spain · 2021 – 2026",
    "How Spain changed between Luis Enrique and Luis de la Fuente",
    f"Explore {len(dataset)} matches at {tournaments}, using one set of match "
    "and event definitions across both eras.")

if matches.empty:
    ui.empty_state("No matches are available.")
    st.stop()

metrics = ["possession_pass_share", "passes_per90", "pass_completion",
           "shots_per90", "npxg_model_per90", "npxg_per_shot"]
comparison = M.era_comparison(sel.team_stats, metrics)
headline = comparison.set_index("metric")
shown_era = sel.single_era or C.ERAS[1]
records = {era: M.record(matches[matches["era"].eq(era)]) for era in sel.eras}
record = records[shown_era]
old_rate = records[C.ERAS[0]]["win_pct"] if sel.both_eras else None

ui.section("Headline", sel.describe())
ui.kpi_row([
    dict(label="Selected matches", value=len(matches), decimals=0, accent=C.BRAND,
         sub=" · ".join(f"{row['matches']} under {C.ERA_SHORT[era]}"
                        for era, row in records.items())),
    dict(label="Win rate", value=record["win_pct"], unit="%", decimals=0,
         accent=C.era_color(shown_era), sub=f"{M.record_text(record)} under {shown_era}",
         delta_pct=record["win_pct"] - old_rate if old_rate is not None else None,
         delta_unit=" pts", higher_is_better=True),
    *[ui.metric_card(headline, metric, shown_era, compare=sel.both_eras)
      for metric in metrics],
], per_row=4)

if sel.both_eras:
    ui.notice(M.style_summary(comparison), label="Possession and pass volume")
ui.notice(M.sample_note(matches), kind="caution", label="How to read the comparison")

ui.section("The two tenures",
           "One score pill per match in date order. Hover for the opponent and shootout score.")
for era in sel.eras:
    subset = matches[matches["era"].eq(era)]
    rec = records[era]
    left, right = st.columns([1, 2.1], gap="medium")
    with left:
        ui.kpi(era, M.record_text(rec), accent=C.era_color(era),
               sub=f"{rec['matches']} matches · {rec['gf']} scored, "
                   f"{rec['ga']} conceded · {rec['ppm']:.2f} points per match")
    with right:
        st.caption(", ".join(C.tournament_label(t) for t in sel.tournaments
                             if C.TOURNAMENT_ERA[t] == era))
        ui.form_string(subset)
        st.caption(" · ".join(f"{row.opponent} {row.scoreline}"
                              for row in M.with_scorelines(subset).itertuples()))
    st.markdown("")

ui.section("Where to go next")
guide = [
    ("Overview", "Compare the eras metric by metric and see every selected result."),
    ("Luis Enrique", "Explore Spain’s EURO 2020 and World Cup 2022 campaigns."),
    ("Luis de la Fuente", "Explore Spain’s EURO 2024 and World Cup 2026 campaigns."),
    ("Passing", "Compare volume, completion and progression, and map individual passes."),
    ("Shooting", "Explore shot maps and compare chance quality."),
    ("Possession", "See how Spain’s share of attempted passes varied by match."),
    ("Final third", "Explore passes into the final third and box, and progressive carries."),
    ("Players", "See which players recorded events under both managers."),
]
for start in range(0, len(guide), 4):
    for col, (name, blurb) in zip(st.columns(4, gap="medium"), guide[start:start + 4]):
        with col:
            ui.kpi(name, "", accent=C.BRAND, sub=blurb)
    st.markdown("")

ui.footer()
