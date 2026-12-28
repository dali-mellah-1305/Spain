"""Validate the exported match and event CSVs without modifying them."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

TOURNAMENTS = {
    "EURO2020": ("StatsBomb", "Luis Enrique", 6),
    "WC2022": ("StatsBomb", "Luis Enrique", 4),
    "EURO2024": ("StatsBomb", "Luis de la Fuente", 7),
    "WC2026": ("WhoScored", "Luis de la Fuente", 8),
}

PASS_COUNTS = {
    "passes": None, "passes_completed": "outcome_success",
    "progressive_passes": "is_progressive",
    "passes_into_final_third": "into_final_third", "passes_into_box": "into_box",
    "key_passes": "is_key_pass", "crosses": "is_cross",
}
DEFENCE = {
    "tackles_won": ("tackle", True), "interceptions": ("interception", False),
    "clearances": ("clearance", False), "ball_recoveries": ("ball_recovery", False),
    "dribbles_completed": ("dribble", True),
}
EVENT_TYPES = {
    "pass", "shot", "carry", "ball_recovery", "interception", "clearance", "tackle",
    "block", "dribble", "dribbled_past", "aerial", "foul", "dispossessed", "miscontrol",
    "keeper", "own_goal_for", "own_goal_against",
}
METRICS = {
    *PASS_COUNTS, *DEFENCE, "shots", "shots_on_target", "shots_blocked", "np_shots",
    "penalties", "goals_non_og", "xg_model", "xg_statsbomb", "npxg_model",
    "npxg_statsbomb", "carries", "progressive_carries",
}
CONTEXT = ["source", "era", "tournament", "date", "opponent"]
OPTIONAL_MATCH_COLUMNS = {
    "shootout", "shootout_for", "shootout_against", "xg_statsbomb", "npxg_statsbomb",
    "carries", "progressive_carries", "opp_xg_statsbomb", "opp_npxg_statsbomb",
    "opp_carries", "opp_progressive_carries",
}
MATCH_COLUMNS = {
    *CONTEXT, "match_id", "match_no", "tournament_label", "round", "venue",
    "goals_for", "goals_against", "result", "points", "extra_time", "minutes",
    "shootout", "shootout_for", "shootout_against", "pass_share",
    "pass_completion", *METRICS, *(f"opp_{metric}" for metric in METRICS),
}
EVENT_COLUMNS = {
    *CONTEXT, "match_id", "event_id", "period", "minute", "second", "team", "is_spain",
    "player", "event_type", "x", "y", "end_x", "end_y", "outcome_success",
    "is_throw_in", "is_corner", "is_free_kick", "is_goal_kick", "is_kick_off",
    "is_set_piece", "is_cross", "is_key_pass", "is_assist", "is_progressive",
    "into_final_third", "into_box", "shot_outcome", "is_penalty", "is_header",
    "is_direct_free_kick", "xg_statsbomb", "xg_model", "xg", "xg_source",
}


def counts_match(expected: pd.Series, events: pd.DataFrame) -> bool:
    expected = expected.dropna()
    actual = events.groupby("match_id").size().reindex(expected.index, fill_value=0)
    return actual.eq(expected).all()


def xg_matches(expected: pd.Series, shots: pd.DataFrame, column: str) -> bool:
    expected = expected.dropna()
    sums = shots.groupby("match_id")[column].sum(min_count=1)
    # Match totals are rounded to three decimal places in the published CSV.
    return np.allclose(expected, sums.reindex(expected.index, fill_value=0), atol=0.001, rtol=0)


def validate(matches: pd.DataFrame, events: pd.DataFrame) -> list[tuple[str, bool]]:
    checks = [
        ("Match schema and required values", MATCH_COLUMNS <= set(matches.columns)
         and matches[list(MATCH_COLUMNS - OPTIONAL_MATCH_COLUMNS)].notna().all().all()),
        ("Event schema", EVENT_COLUMNS <= set(events.columns)),
    ]
    if not all(passed for _, passed in checks):
        return checks

    matches = matches.set_index("match_id")
    passes = events[events["event_type"].eq("pass")]
    shots = events[events["event_type"].eq("shot")]
    carries = events[events["event_type"].eq("carry")]
    penalties = matches["shootout"].notna()
    source_statsbomb = matches["source"].eq("StatsBomb")
    official_shot = shots["source"].eq("StatsBomb")
    differences = matches["goals_for"] - matches["goals_against"]
    periods = events.groupby("match_id")["period"].max()
    context = events.merge(matches[CONTEXT], left_on="match_id", right_index=True,
                           how="left", suffixes=("", "_match"))
    checks.extend([
        ("25 unique matches in chronological order",
         len(matches) == 25 and matches.index.is_unique and matches.index.notna().all()
         and matches["match_no"].tolist() == list(range(1, 26))
         and matches["date"].is_monotonic_increasing),
        ("55,508 events and both teams represented in every match",
         len(events) == 55_508 and set(events["event_type"]) <= EVENT_TYPES
         and events.groupby("match_id")["is_spain"].nunique().eq(2).all()),
        ("Every event has a unique identifier",
         events["event_id"].notna().all() and events["event_id"].is_unique),
        ("Tournament, era and provider coverage",
         matches.groupby(["tournament", "source", "era"]).size().to_dict()
         == {(code, source, era): count for code, (source, era, count) in TOURNAMENTS.items()}),
        ("Events match their fixture context and team",
         all(context[col].eq(context[f"{col}_match"]).all() for col in CONTEXT)
         and events.loc[events["is_spain"], "team"].eq("Spain").all()
         and events.loc[~events["is_spain"], "team"].eq(
             events.loc[~events["is_spain"], "opponent"]).all()),
        ("Regulation and extra-time events only",
         events["period"].between(1, 4).all() and events["minute"].ge(0).all()
         and events["second"].between(0, 59).all()),
        ("StatsBomb pitch bounds and paired coordinates",
         events["x"].between(0, 120).all() and events["y"].between(0, 80).all()
         and events["end_x"].dropna().between(0, 120).all()
         and events["end_y"].dropna().between(0, 80).all()
         and events["end_x"].isna().eq(events["end_y"].isna()).all()
         and pd.concat([passes, carries])[["end_x", "end_y"]].notna().all().all()),
        ("Minutes and six extra-time matches",
         matches["extra_time"].sum() == 6
         and matches["minutes"].eq(np.where(matches["extra_time"], 120, 90)).all()
         and periods.reindex(matches.index).eq(np.where(matches["extra_time"], 4, 2)).all()),
        ("Results and points from scores before shootouts",
         matches["result"].eq(np.select([differences.gt(0), differences.lt(0)],
                                        ["W", "L"], default="D")).all()
         and matches["points"].eq(matches["result"].map({"W": 3, "D": 1, "L": 0})).all()),
        ("Shootout scores are stored separately",
         matches.loc[penalties, "result"].eq("D").all()
         and matches.loc[penalties, "extra_time"].all()
         and matches[["shootout_for", "shootout_against"]].notna().eq(penalties, axis=0).all().all()
         and matches.loc[penalties, "shootout"].isin(["won", "lost"]).all()
         and matches.loc[penalties, "shootout"].eq(np.where(
             matches.loc[penalties, "shootout_for"] > matches.loc[penalties, "shootout_against"],
             "won", "lost")).all()
         and matches.loc[penalties, "shootout_for"].ne(matches.loc[penalties, "shootout_against"]).all()),
    ])

    checks_by_side = {"goals": [], "passes": [], "pass_flags": [], "shots": [],
                      "xg": [], "carries": [], "defence": []}
    for is_spain, prefix, goal_col in ((True, "", "goals_for"), (False, "opp_", "goals_against")):
        side = events[events["is_spain"].eq(is_spain)]
        side_passes = passes[passes["is_spain"].eq(is_spain)]
        side_shots = shots[shots["is_spain"].eq(is_spain)]
        side_carries = carries[carries["is_spain"].eq(is_spain)]
        goals = side_shots[side_shots["shot_outcome"].eq("goal")]
        shot_counts = {
            "shots": side_shots, "goals_non_og": goals,
            "shots_on_target": side_shots[side_shots["shot_outcome"].isin(["goal", "saved"])],
            "shots_blocked": side_shots[side_shots["shot_outcome"].eq("blocked")],
            "np_shots": side_shots[side_shots["is_penalty"].eq(False)],
            "penalties": side_shots[side_shots["is_penalty"].eq(True)],
        }
        checks_by_side["goals"].append(counts_match(
            matches[goal_col], pd.concat([goals, side[side["event_type"].eq("own_goal_for")]])))
        for metric, flag in PASS_COUNTS.items():
            subset = side_passes if flag is None else side_passes[side_passes[flag].eq(True)]
            group = "passes" if metric in {"passes", "passes_completed"} else "pass_flags"
            checks_by_side[group].append(counts_match(matches[prefix + metric], subset))
        checks_by_side["shots"].extend(
            counts_match(matches[prefix + metric], subset) for metric, subset in shot_counts.items()
        )
        for column in ("xg_model", "xg_statsbomb"):
            if column == "xg_statsbomb":
                checks_by_side["xg"].append(
                    matches[prefix + column].notna().eq(source_statsbomb).all()
                    and matches[prefix + "np" + column].notna().eq(source_statsbomb).all())
            else:
                checks_by_side["xg"].append(matches[
                    [prefix + column, prefix + "np" + column]].notna().all().all())
            checks_by_side["xg"].extend([
                xg_matches(matches[prefix + column], side_shots, column),
                xg_matches(matches[prefix + "np" + column], shot_counts["np_shots"], column),
            ])
        for metric, subset in (("carries", side_carries), ("progressive_carries",
                                side_carries[side_carries["is_progressive"]])):
            checks_by_side["carries"].append(matches[prefix + metric].notna().eq(source_statsbomb).all()
                                              and counts_match(matches[prefix + metric], subset))
        for metric, (event_type, success_only) in DEFENCE.items():
            mask = side["event_type"].eq(event_type)
            if success_only:
                mask &= side["outcome_success"].eq(True)
            checks_by_side["defence"].append(counts_match(matches[prefix + metric], side[mask]))

    checks.extend([
        ("Both scorelines reconcile with goals and own goals", all(checks_by_side["goals"])),
        ("Pass totals, completion and pass share", all(checks_by_side["passes"])
         and np.allclose(matches["pass_share"],
                         matches["passes"] / (matches["passes"] + matches["opp_passes"]) * 100,
                         atol=0.0051, rtol=0)
         and np.allclose(matches["pass_completion"], matches["passes_completed"] / matches["passes"] * 100,
                         atol=0.00051, rtol=0)),
        ("Progressive passes, entries, key passes and crosses",
         all(checks_by_side["pass_flags"])
         and not (passes["is_cross"].eq(True) & passes["is_corner"].eq(True)).any()),
        ("Shots, blocked shots, shots on target and penalties",
         all(checks_by_side["shots"])
         and shots["shot_outcome"].isin(["goal", "saved", "blocked", "off_target", "post"]).all()),
        ("Model xG, non-penalty xG and official xG provenance",
         all(checks_by_side["xg"]) and shots["xg_model"].between(0, 1).all()
         and shots["xg_statsbomb"].notna().eq(official_shot).all()
         and shots["xg_source"].eq(np.where(official_shot, "official_statsbomb", "estimated_model")).all()
         and np.allclose(shots["xg"], shots["xg_statsbomb"].fillna(shots["xg_model"]))),
        ("StatsBomb-only carry coverage and totals",
         all(checks_by_side["carries"]) and carries["source"].eq("StatsBomb").all()),
        ("Defensive actions and completed dribbles reconcile", all(checks_by_side["defence"])),
    ])
    return checks


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    directory = parser.parse_args().directory
    if directory == Path("data/processed") and not directory.is_dir():
        directory = Path(__file__).resolve().parents[1] / "Data" / "processed"
    try:
        matches = pd.read_csv(directory / "spain_matches.csv")
        events = pd.read_csv(directory / "spain_events.csv", low_memory=False)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    checks = validate(matches, events)
    for name, passed in checks:
        print(f"{'PASS' if passed else 'FAIL'}  {name}")
    passed = sum(passed for _, passed in checks)
    print(f"{passed}/{len(checks)} checks passed")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
