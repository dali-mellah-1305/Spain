"""Rebuild spain_matches.csv and spain_events.csv from the public sources.

    python scripts/fetch_data.py
    python scripts/build_dataset.py [--raw-dir Data/raw] [--out Data/processed]
    python scripts/validate.py Data/processed

The harmonisation rules are documented in README_dataset.md.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from mplsoccer import Standardizer

import xg_model
from fetch_data import DEFAULT_RAW, STATSBOMB_TOURNAMENTS, WC2026_FILES

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "Data" / "processed"

TOURNAMENTS = {  # code -> (label, era)
    "EURO2020": ("EURO 2020", "Luis Enrique"),
    "WC2022": ("World Cup 2022", "Luis Enrique"),
    "EURO2024": ("EURO 2024", "Luis de la Fuente"),
    "WC2026": ("World Cup 2026", "Luis de la Fuente"),
}
#: The WhoScored files do not name the round. Same order as WC2026_FILES.
WC2026_ROUNDS = ["Group Stage"] * 3 + ["Round of 32", "Round of 16", "Quarter-finals",
                                       "Semi-finals", "Final"]

#: StatsBomb nicknames replaced so that a player has one name in both sources.
PLAYER_NAMES = {
    "Daniel Olmo": "Dani Olmo", "Ferrán Torres": "Ferran Torres",
    "Daniel Carvajal": "Dani Carvajal", "Marco Asensio Willemsen": "Marco Asensio",
}

STATSBOMB_TYPES = {
    "Pass": "pass", "Shot": "shot", "Carry": "carry", "Ball Recovery": "ball_recovery",
    "Interception": "interception", "Clearance": "clearance", "Block": "block",
    "Dribble": "dribble", "Dribbled Past": "dribbled_past", "Foul Committed": "foul",
    "Dispossessed": "dispossessed", "Miscontrol": "miscontrol", "Goal Keeper": "keeper",
    "Own Goal For": "own_goal_for", "Own Goal Against": "own_goal_against",
}
STATSBOMB_DUELS = {"Tackle": "tackle", "Aerial Lost": "aerial"}
STATSBOMB_SHOTS = {
    "Goal": "goal", "Saved": "saved", "Saved to Post": "saved", "Blocked": "blocked",
    "Post": "post", "Off T": "off_target", "Wayward": "off_target",
    "Saved Off Target": "off_target",
}
WHOSCORED_TYPES = {
    "Pass": "pass", "OffsidePass": "pass", "Goal": "shot", "MissedShots": "shot",
    "SavedShot": "shot", "ShotOnPost": "shot", "Aerial": "aerial",
    "BallRecovery": "ball_recovery", "BlockedPass": "block", "Challenge": "dribbled_past",
    "Clearance": "clearance", "Dispossessed": "dispossessed", "Interception": "interception",
    "Tackle": "tackle", "TakeOn": "dribble", "Foul": "foul", "Claim": "keeper",
    "KeeperPickup": "keeper", "KeeperSweeper": "keeper", "Punch": "keeper",
    "Save": "keeper", "Smother": "keeper",
}
WHOSCORED_SHOTS = {"Goal": "goal", "MissedShots": "off_target", "SavedShot": "saved",
                   "ShotOnPost": "post"}
WHOSCORED_PERIODS = {"FirstHalf": 1, "SecondHalf": 2, "FirstPeriodOfExtraTime": 3,
                     "SecondPeriodOfExtraTime": 4}

PASS_TYPES = ["is_throw_in", "is_corner", "is_free_kick", "is_goal_kick", "is_kick_off"]
STATSBOMB_PASS_TYPES = dict(zip(
    PASS_TYPES, ["Throw-in", "Corner", "Free Kick", "Goal Kick", "Kick Off"]))

EVENT_COLUMNS = [
    "source", "match_id", "event_id", "tournament", "era", "date", "opponent", "period",
    "minute", "second", "team", "is_spain", "player", "event_type", "x", "y", "end_x",
    "end_y", "outcome_success", *PASS_TYPES, "is_set_piece", "is_cross", "is_key_pass",
    "is_assist", "is_progressive", "into_final_third", "into_box", "shot_outcome",
    "is_penalty", "is_header", "is_direct_free_kick", "xg_statsbomb", "xg_model", "xg",
    "xg_source",
]


# --------------------------------------------------------------------------- #
# Readers: one per provider, both returning (match context, events)
# --------------------------------------------------------------------------- #

def match_context(source: str, match_id, code: str, date: str, round_name: str,
                  home: str, away: str) -> dict:
    label, era = TOURNAMENTS[code]
    return {
        "match_id": f"{'SB' if source == 'StatsBomb' else 'WS'}_{match_id}",
        "source": source, "era": era, "tournament": code, "tournament_label": label,
        "date": date, "round": round_name, "opponent": away if home == "Spain" else home,
        "venue": "home" if home == "Spain" else "away",
        "shootout": np.nan, "shootout_for": np.nan, "shootout_against": np.nan,
    }


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_statsbomb_match(raw: Path, code: str, info: dict) -> tuple[dict, pd.DataFrame]:
    match_id = info["match_id"]
    context = match_context("StatsBomb", match_id, code, info["match_date"],
                            info["competition_stage"]["name"],
                            info["home_team"]["home_team_name"],
                            info["away_team"]["away_team_name"])
    names = {player["player_id"]: player["player_nickname"] or player["player_name"]
             for team in read_json(raw / "lineups" / f"{match_id}.json")
             for player in team["lineup"]}
    rows, shootout = [], []
    for event in read_json(raw / "events" / f"{match_id}.json"):
        kind = STATSBOMB_TYPES.get(event["type"]["name"])
        if event["type"]["name"] == "Duel":
            kind = STATSBOMB_DUELS[event["duel"]["type"]["name"]]
        if kind is None:
            continue
        if event["period"] == 5:
            if kind == "shot":
                shootout.append((event["team"]["name"],
                                 event["shot"]["outcome"]["name"] == "Goal"))
            continue
        name = names[event["player"]["id"]] if "player" in event else np.nan
        row = {
            "event_id": event["id"], "period": event["period"], "minute": event["minute"],
            "second": event["second"], "team": event["team"]["name"],
            "player": PLAYER_NAMES.get(name, name), "event_type": kind,
            "x": event["location"][0], "y": event["location"][1],
        }
        if kind == "pass":
            details = event["pass"]
            pass_type = details.get("type", {}).get("name")
            row.update({flag: pass_type == value
                        for flag, value in STATSBOMB_PASS_TYPES.items()})
            row.update({
                "end_x": details["end_location"][0], "end_y": details["end_location"][1],
                "outcome_success": "outcome" not in details,
                "is_cross": details.get("cross", False) and pass_type != "Corner",
                "is_assist": details.get("goal_assist", False),
                "is_key_pass": details.get("shot_assist", False)
                or details.get("goal_assist", False),
            })
        elif kind == "carry":
            end = event["carry"]["end_location"]
            row.update(end_x=end[0], end_y=end[1], outcome_success=True)
        elif kind == "shot":
            shot = event["shot"]
            row.update({
                "shot_outcome": STATSBOMB_SHOTS[shot["outcome"]["name"]],
                "is_penalty": shot["type"]["name"] == "Penalty",
                "is_header": shot["body_part"]["name"] == "Head",
                "is_direct_free_kick": shot["type"]["name"] == "Free Kick",
                "xg_statsbomb": shot["statsbomb_xg"],
            })
        elif kind == "tackle":
            row["outcome_success"] = event["duel"]["outcome"]["name"] in {
                "Won", "Success In Play", "Success Out"}
        elif kind == "dribble":
            row["outcome_success"] = event["dribble"]["outcome"]["name"] == "Complete"
        elif kind == "ball_recovery":
            row["outcome_success"] = not event.get("ball_recovery", {}).get(
                "recovery_failure", False)
        rows.append(row)
    if shootout:
        scored = sum(goal for team, goal in shootout if team == "Spain")
        conceded = sum(goal for team, goal in shootout if team != "Spain")
        context.update(shootout="won" if scored > conceded else "lost",
                       shootout_for=scored, shootout_against=conceded)
    return context, pd.DataFrame(rows)


def read_whoscored_match(path: Path, round_name: str) -> tuple[dict, pd.DataFrame]:
    raw = pd.read_csv(path, low_memory=False)
    first = raw.iloc[0]
    context = match_context("WhoScored", first["match_id"], "WC2026", first["match_date"],
                            round_name, first["home_team"], first["away_team"])
    if "PenaltyShootout" in set(raw["period_name"]):
        raise NotImplementedError(f"{path.name}: shootouts are not handled for WhoScored files")

    def flag(name: str) -> pd.Series:
        column = f"qual_{name}"
        if column not in raw:
            return pd.Series(False, index=raw.index)
        return raw[column].notna() & raw[column].astype(str).ne("False")

    # The provider's own `id` repeats within some files. Its event number is
    # unique per team, so match + team + event number identifies the event.
    events = pd.DataFrame({
        "event_id": str(first["match_id"]) + "-" + raw["teamId"].astype(int).astype(str) 
        + "-" + raw["eventId"].astype(int).astype(str),
        "period": raw["period_name"].map(WHOSCORED_PERIODS), "minute": raw["minute"],
        "second": raw["second"].fillna(0).astype(int), "team": raw["team"],
        "player": raw["player"], "event_type": raw["event"].map(WHOSCORED_TYPES),
    })
    # Opta logs a foul twice (committed / won) and a defender's block as a save.
    events.loc[raw["event"].eq("Foul") & raw["outcome"].eq("Successful"), "event_type"] = None
    events.loc[raw["event"].eq("Save") & flag("OutfielderBlock"), "event_type"] = "block"
    own_goal = raw["event"].eq("Goal") & flag("OwnGoal")
    events.loc[own_goal, "event_type"] = "own_goal_against"

    pitch = Standardizer(pitch_from="opta", pitch_to="statsbomb")
    events["x"], events["y"] = pitch.transform(raw["x"], raw["y"])
    end_x, end_y = pitch.transform(raw["endX"], raw["endY"])

    kind = events["event_type"]
    passes, shots = kind.eq("pass"), kind.eq("shot")
    events["end_x"] = pd.Series(end_x, index=raw.index).where(passes)
    events["end_y"] = pd.Series(end_y, index=raw.index).where(passes)
    success = raw["outcome"].eq("Successful") & raw["event"].ne("OffsidePass")
    events["outcome_success"] = success.astype(object).where(
        kind.isin(["pass", "tackle", "dribble", "ball_recovery"]))

    # Kick-offs are not tagged: only the first pass of each period is identified.
    kick_off = pd.Series(False, index=raw.index)
    kick_off[events[passes].groupby("period").head(1).index] = True
    pass_flags = {
        "is_throw_in": flag("ThrowIn"), "is_corner": flag("CornerTaken"),
        "is_free_kick": flag("FreekickTaken"), "is_goal_kick": flag("GoalKick"),
        "is_kick_off": kick_off, "is_cross": flag("Cross") & ~flag("CornerTaken"),
        "is_key_pass": flag("KeyPass"), "is_assist": flag("IntentionalGoalAssist"),
    }
    for name, values in pass_flags.items():
        events[name] = values.astype(object).where(passes)
    events["shot_outcome"] = raw["event"].map(WHOSCORED_SHOTS).mask(
        raw["event"].eq("SavedShot") & flag("Blocked"), "blocked").where(shots)
    for name, values in {"is_penalty": flag("Penalty"), "is_header": flag("Head"),
                         "is_direct_free_kick": flag("DirectFreekick")}.items():
        events[name] = values.astype(object).where(shots)

    # StatsBomb logs an own goal once for each team, so add the missing side.
    benefit = events[own_goal].copy()
    benefit["event_id"] += "-for"
    benefit["event_type"] = "own_goal_for"
    benefit["team"] = np.where(benefit["team"].eq("Spain"), context["opponent"], "Spain")
    benefit["player"] = np.nan
    events = pd.concat([events, benefit]).sort_index(kind="stable")
    return context, events[events["event_type"].notna() & events["period"].notna()]


# --------------------------------------------------------------------------- #
# Shared rules
# --------------------------------------------------------------------------- #

def in_box(x: pd.Series, y: pd.Series) -> pd.Series:
    return x.ge(102) & y.between(18, 62)


def true(series: pd.Series) -> pd.Series:
    """Missing flags count as False."""
    return series.eq(True)


def finish_events(context: dict, events: pd.DataFrame, model: dict) -> pd.DataFrame:
    """Add the match context, the derived flags and the xG columns."""
    events = events.reindex(columns=EVENT_COLUMNS).copy()
    for name in ("source", "match_id", "tournament", "era", "date", "opponent"):
        events[name] = context[name]
    events["is_spain"] = events["team"].eq("Spain")
    passes, shots = events["event_type"].eq("pass"), events["event_type"].eq("shot")

    completed = passes & true(events["outcome_success"])
    events["is_set_piece"] = np.logical_or.reduce([true(events[name]) for name in PASS_TYPES])
    start = np.hypot(120 - events["x"], 40 - events["y"])
    end = np.hypot(120 - events["end_x"], 40 - events["end_y"])
    moved = (completed & ~events["is_set_piece"]) | events["event_type"].eq("carry")
    events["is_progressive"] = moved & end.le(0.75 * start)
    events["into_final_third"] = completed & events["x"].lt(80) & events["end_x"].ge(80)
    events["into_box"] = (completed & in_box(events["end_x"], events["end_y"])
                          & ~in_box(events["x"], events["y"])
                          & ~true(events["is_corner"]) & ~true(events["is_throw_in"]))

    taken = events[shots]
    estimate = xg_model.predict(model, taken["x"], taken["y"], true(taken["is_header"]),
                                true(taken["is_direct_free_kick"]))
    events.loc[shots, "xg_model"] = np.where(true(taken["is_penalty"]),
                                             xg_model.PENALTY_XG, estimate)
    for name in ("xg_model", "xg_statsbomb"):
        events[name] = events[name].astype(float)
    events["xg"] = events["xg_statsbomb"].fillna(events["xg_model"])
    events["xg_source"] = pd.Series(
        np.where(events["xg_statsbomb"].notna(), "official_statsbomb", "estimated_model"),
        index=events.index).where(shots)
    events["period"] = events["period"].astype(int)
    # Stable: simultaneous events keep the provider's order.
    return events.sort_values(["period", "minute", "second"], kind="stable")


def team_totals(events: pd.DataFrame, has_statsbomb: bool) -> dict:
    kind = events["event_type"]
    success = true(events["outcome_success"])
    passes, shots, carries = (events[kind.eq(name)] for name in ("pass", "shot", "carry"))
    open_shots = shots[~true(shots["is_penalty"])]
    outcome = shots["shot_outcome"]

    def xg(frame: pd.DataFrame, column: str) -> float:
        return round(frame[column].sum(), 3)

    totals = {
        "passes": len(passes), "passes_completed": true(passes["outcome_success"]).sum(),
        "progressive_passes": passes["is_progressive"].sum(),
        "passes_into_final_third": passes["into_final_third"].sum(),
        "passes_into_box": passes["into_box"].sum(),
        "key_passes": true(passes["is_key_pass"]).sum(),
        "crosses": true(passes["is_cross"]).sum(),
        "shots": len(shots), "shots_on_target": outcome.isin(["goal", "saved"]).sum(),
        "shots_blocked": outcome.eq("blocked").sum(), "np_shots": len(open_shots),
        "penalties": len(shots) - len(open_shots), "goals_non_og": outcome.eq("goal").sum(),
        "xg_model": xg(shots, "xg_model"), "npxg_model": xg(open_shots, "xg_model"),
        "xg_statsbomb": xg(shots, "xg_statsbomb") if has_statsbomb else np.nan,
        "npxg_statsbomb": xg(open_shots, "xg_statsbomb") if has_statsbomb else np.nan,
        "tackles_won": (kind.eq("tackle") & success).sum(),
        "interceptions": kind.eq("interception").sum(),
        "clearances": kind.eq("clearance").sum(),
        "ball_recoveries": kind.eq("ball_recovery").sum(),
        "dribbles_completed": (kind.eq("dribble") & success).sum(),
        "carries": len(carries) if has_statsbomb else np.nan,
        "progressive_carries": carries["is_progressive"].sum() if has_statsbomb else np.nan,
    }
    return {name: float(value) for name, value in totals.items()}


def round_events(events: pd.DataFrame) -> pd.DataFrame:
    """Published precision. Applied last: totals are computed on exact values."""
    precision = {**dict.fromkeys(["x", "y", "end_x", "end_y"], 2),
                 **dict.fromkeys(["xg_statsbomb", "xg_model", "xg"], 4)}
    return events.assign(**{name: events[name].astype(float).round(decimals)
                            for name, decimals in precision.items()})


def match_row(context: dict, events: pd.DataFrame) -> dict:
    spain, opponent = events[events["is_spain"]], events[~events["is_spain"]]

    def goals(side: pd.DataFrame) -> int:
        return int(side["shot_outcome"].eq("goal").sum()
                   + side["event_type"].eq("own_goal_for").sum())

    scored, conceded = goals(spain), goals(opponent)
    result = "W" if scored > conceded else "L" if scored < conceded else "D"
    extra_time = bool(events["period"].max() > 2)
    has_statsbomb = context["source"] == "StatsBomb"
    own, other = team_totals(spain, has_statsbomb), team_totals(opponent, has_statsbomb)
    shootout = {name: context[name] for name in ("shootout", "shootout_for", "shootout_against")}
    fixture = {name: value for name, value in context.items() if name not in shootout}
    return {
        **fixture, "goals_for": scored, "goals_against": conceded, "result": result,
        "points": {"W": 3, "D": 1, "L": 0}[result], "extra_time": extra_time,
        "minutes": 120 if extra_time else 90, **shootout,
        "pass_share": round(100 * own["passes"] / (own["passes"] + other["passes"]), 3),
        "pass_completion": round(100 * own["passes_completed"] / own["passes"], 3),
        **own, **{f"opp_{name}": value for name, value in other.items()},
    }


def build(raw_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    model = xg_model.load_model()
    statsbomb = raw_dir / "statsbomb"
    games = []
    for code in STATSBOMB_TOURNAMENTS:
        for info in read_json(statsbomb / "matches" / f"{code}.json"):
            if "Spain" in (info["home_team"]["home_team_name"],
                           info["away_team"]["away_team_name"]):
                games.append(read_statsbomb_match(statsbomb, code, info))
    for name, round_name in zip(WC2026_FILES, WC2026_ROUNDS, strict=True):
        games.append(read_whoscored_match(raw_dir / "wc2026" / name, round_name))

    games.sort(key=lambda game: game[0]["date"])
    events = [finish_events(context, frame, model) for context, frame in games]
    matches = pd.DataFrame([match_row(context, frame)
                            for (context, _), frame in zip(games, events)])
    matches.insert(0, "match_no", range(1, len(matches) + 1))
    # As objects, so that a column empty for one match does not change the dtype.
    return matches, pd.concat([round_events(frame).astype(object) for frame in events], ignore_index=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    if not (args.raw_dir / "wc2026").is_dir():
        parser.error(f"no source files in {args.raw_dir}: run scripts/fetch_data.py first")
    matches, events = build(args.raw_dir)
    args.out.mkdir(parents=True, exist_ok=True)
    matches.to_csv(args.out / "spain_matches.csv", index=False)
    events.to_csv(args.out / "spain_events.csv", index=False)
    print(f"{len(matches)} matches and {len(events):,} events written to {args.out}")


if __name__ == "__main__":
    main()
