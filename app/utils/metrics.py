"""Aggregations over the harmonised dataset."""
from collections.abc import Sequence

import numpy as np
import pandas as pd

from . import config as C

METRIC_META = {
    "possession_pass_share": ("Possession (pass share)", "%", 1),
    "passes_per90": ("Passes attempted", "/90", 0),
    "passes_completed_per90": ("Passes completed", "/90", 0),
    "pass_completion": ("Pass completion", "%", 1),
    "progressive_passes_per90": ("Progressive passes", "/90", 1),
    "key_passes_per90": ("Key passes", "/90", 1),
    "crosses_per90": ("Crosses", "/90", 1),
    "passes_into_final_third_per90": ("Passes into final third", "/90", 1),
    "passes_into_box_per90": ("Passes into the box", "/90", 1),
    "shots_per90": ("Shots", "/90", 1),
    "shots_on_target_per90": ("Shots on target", "/90", 1),
    "goals_for_per90": ("Goals", "/90", 2),
    "xg_model_per90": ("Model xG", "/90", 2),
    "npxg_model_per90": ("Model non-penalty xG", "/90", 2),
    "npxg_per_shot": ("Non-penalty xG per shot", "", 3),
    "shot_accuracy_pct": ("Shot accuracy", "%", 1),
    "carries_per90": ("Ball carries", "/90", 0),
    "progressive_carries_per90": ("Progressive carries", "/90", 1),
    "tackles_won_per90": ("Tackles won", "/90", 1),
    "interceptions_per90": ("Interceptions", "/90", 1),
    "clearances_per90": ("Clearances", "/90", 1),
    "ball_recoveries_per90": ("Ball recoveries", "/90", 1),
}
PER90_COLUMNS = [metric.removesuffix("_per90") for metric in METRIC_META
                 if metric.endswith("_per90")]
OUTCOME_METRICS = {
    "shots_on_target_per90", "goals_for_per90",
    "xg_model_per90", "npxg_model_per90", "npxg_per_shot", "shot_accuracy_pct",
}


def label_of(metric: str) -> str:
    return METRIC_META[metric][0]


def unit_of(metric: str) -> str:
    return METRIC_META[metric][1]


def decimals_of(metric: str) -> int:
    return METRIC_META[metric][2]


def with_per90(matches: pd.DataFrame) -> pd.DataFrame:
    rates = matches[PER90_COLUMNS].mul(90 / matches["minutes"], axis=0)
    return matches.assign(
        **rates.add_suffix("_per90"),
        shot_accuracy_pct=100 * matches["shots_on_target"] / matches["shots"].replace(0, np.nan),
    )


def non_penalty_xg_per_shot(npxg_total, shot_count):
    return npxg_total / np.where(shot_count > 0, shot_count, np.nan)


def metric_value(matches: pd.DataFrame, metric: str) -> float:
    if metric == "npxg_per_shot":
        return non_penalty_xg_per_shot(
            matches["npxg_model"].sum(min_count=1), matches["np_shots"].sum())
    return matches[metric].mean()


def change(old: float, new: float, metric: str) -> float:
    if pd.isna(old) or pd.isna(new):
        return np.nan
    if unit_of(metric) == "%":
        return new - old
    return 100 * (new - old) / abs(old) if old else np.nan


def change_unit(metric: str) -> str:
    return " pts" if unit_of(metric) == "%" else "%"


def era_comparison(matches: pd.DataFrame, metrics: Sequence[str]) -> pd.DataFrame:
    groups = [matches[matches["era"].eq(era)] for era in C.ERAS]
    rows = []
    for metric in metrics:
        old, new = [metric_value(group, metric) for group in groups]
        coverage_col = "npxg_model" if metric == "npxg_per_shot" else metric
        covered = [group[coverage_col].count() for group in groups]
        rows.append({
            "metric": metric, "label": label_of(metric), "unit": unit_of(metric),
            "decimals": decimals_of(metric),
            C.ERAS[0]: old, C.ERAS[1]: new,
            "change": change(old, new, metric), "change_unit": change_unit(metric),
            "higher_is_better": True if metric in OUTCOME_METRICS else None,
            "matches_enrique": f"{covered[0]}/{len(groups[0])}",
            "matches_fuente": f"{covered[1]}/{len(groups[1])}",
        })
    return pd.DataFrame(rows)


def tournament_profile(matches: pd.DataFrame, metrics: Sequence[str]) -> pd.DataFrame:
    rows = []
    for code in C.TOURNAMENTS:
        subset = matches[matches["tournament"].eq(code)]
        if not subset.empty:
            rows.append({"tournament": code, "label": C.tournament_label(code),
                         "era": C.TOURNAMENT_ERA[code],
                         **{metric: metric_value(subset, metric) for metric in metrics}})
    return pd.DataFrame(rows)


def match_timeline(matches: pd.DataFrame) -> pd.DataFrame:
    ordered = matches.sort_values("match_no").copy()
    return ordered.assign(n=range(1, len(ordered) + 1))


def record(matches: pd.DataFrame) -> dict:
    counts = matches["result"].value_counts()
    wins, draws, losses = (int(counts.get(k, 0)) for k in "WDL")
    return {
        "matches": len(matches), "W": wins, "D": draws, "L": losses,
        "gf": int(matches["goals_for"].sum()), "ga": int(matches["goals_against"].sum()),
        "win_pct": 100 * wins / len(matches) if len(matches) else np.nan,
        "ppm": matches["points"].mean(),
    }


def record_text(record: dict) -> str:
    return f"{record['W']}W–{record['D']}D–{record['L']}L"


def sample_note(matches: pd.DataFrame) -> str:
    counts = matches["era"].value_counts()
    return (
        f"Selected sample: {counts.get(C.ERAS[0], 0)} matches under Luis Enrique "
        f"and {counts.get(C.ERAS[1], 0)} under Luis de la Fuente. {C.NOTE_SAMPLE}"
    )


def with_scorelines(matches: pd.DataFrame) -> pd.DataFrame:
    score = matches["goals_for"].astype(str) + "–" + matches["goals_against"].astype(str)
    shootout = matches["shootout"].notna()
    penalties = pd.Series("—", index=matches.index)
    penalties.loc[shootout] = (
        matches.loc[shootout, "shootout_for"].astype(int).astype(str) + "–"
        + matches.loc[shootout, "shootout_against"].astype(int).astype(str)
        + " (" + matches.loc[shootout, "shootout"] + ")"
    )
    return matches.assign(
        scoreline=score.where(~shootout, score + " (pens)"),
        penalty_score=penalties,
    )


def style_summary(comparison: pd.DataFrame) -> str:
    rows = comparison.set_index("metric")
    possession = rows.loc["possession_pass_share"]
    passes = rows.loc["passes_per90"]
    return (
        f"Possession {possession[C.ERAS[0]]:.1f}% → {possession[C.ERAS[1]]:.1f}% "
        f"({possession['change']:+.1f} pts). Passes per 90 "
        f"{passes[C.ERAS[0]]:,.0f} → {passes[C.ERAS[1]]:,.0f} "
        f"({passes['change']:+.1f}%)."
    )


def shot_summary(matches: pd.DataFrame) -> dict:
    shots = matches["shots"].sum()
    on_target = matches["shots_on_target"].sum()
    xg = matches["xg_model"].sum(min_count=1)
    goals = matches["goals_non_og"].sum()
    return {
        "shots": int(shots), "on_target": int(on_target), "goals": int(goals),
        "xg": xg, "npxg_per_shot": metric_value(matches, "npxg_per_shot"),
        "xg_statsbomb": matches["xg_statsbomb"].sum(min_count=1),
        "accuracy_pct": 100 * on_target / shots if shots else np.nan,
        "goals_minus_xg": goals - xg,
    }


def shot_totals(matches: pd.DataFrame, group: str) -> pd.DataFrame:
    rows = []
    for name, subset in matches.groupby(group, sort=False):
        stats = shot_summary(subset)
        rows.append({
            group.title(): C.tournament_label(name) if group == "tournament" else name,
            "Shots": stats["shots"], "On target": stats["on_target"],
            "Goals from shots": stats["goals"], "Model xG": stats["xg"],
            "Non-penalty xG per shot": stats["npxg_per_shot"],
            "Official xG": stats["xg_statsbomb"],
            "Official xG matches": subset["xg_statsbomb"].count(),
            "Accuracy %": stats["accuracy_pct"],
        })
    return pd.DataFrame(rows).round(3)


def pass_origins(passes: pd.DataFrame) -> pd.DataFrame:
    thirds = pd.cut(passes["x"], [-np.inf, 40, 80, np.inf], right=False,
                    labels=["Defensive third", "Middle third", "Final third"])
    return passes.assign(pitch_third=thirds)


def zone_grid(events: pd.DataFrame, nx: int = 6, ny: int = 4) -> pd.DataFrame:
    x_bins = np.linspace(0, 120, nx + 1)
    y_bins = np.linspace(0, 80, ny + 1)
    grid = events.assign(
        xb=pd.cut(events["x"], x_bins, include_lowest=True, labels=False),
        yb=pd.cut(events["y"], y_bins, include_lowest=True, labels=False),
    )
    counts = grid.groupby(["yb", "xb"]).size().rename("events").reset_index()
    return counts.assign(
        share=counts["events"] / counts["events"].sum() * 100,
        x_from=counts["xb"] * 120 / nx, x_to=(counts["xb"] + 1) * 120 / nx,
        y_from=counts["yb"] * 80 / ny, y_to=(counts["yb"] + 1) * 80 / ny,
    )


PLAYER_AXES = ["passes_per90", "progressive_passes_per90", "key_passes_per90",
               "crosses_per90", "shots_per90", "tackles_won_per90",
               "interceptions_per90", "ball_recoveries_per90",
               "progressive_carries_per90"]


def player_profiles(events: pd.DataFrame, matches: pd.DataFrame) -> pd.DataFrame:
    named = events.dropna(subset=["player"])
    kind = named["event_type"]
    passes = kind.eq("pass")
    carries = kind.eq("carry")
    actions = named.assign(
        passes=passes, progressive_passes=passes & named["is_progressive"],
        key_passes=passes & named["is_key_pass"].fillna(False),
        crosses=passes & named["is_cross"].fillna(False),
        shots=kind.eq("shot"), tackles_won=kind.eq("tackle") & named["outcome_success"].fillna(False),
        interceptions=kind.eq("interception"), ball_recoveries=kind.eq("ball_recovery"),
        progressive_carries=carries & named["is_progressive"],
    )
    columns = [metric.removesuffix("_per90") for metric in PLAYER_AXES]
    by_match = actions.groupby(["player", "era", "match_id"])[columns].sum().reset_index()
    by_match = by_match.merge(matches[["match_id", "minutes", "carries"]], on="match_id",
                              validate="many_to_one")
    by_match.loc[by_match["carries"].isna(), "progressive_carries"] = np.nan
    rates = by_match[columns].mul(90 / by_match["minutes"], axis=0).add_suffix("_per90")
    by_match = pd.concat([by_match, rates], axis=1)
    grouped = by_match.groupby(["player", "era"])
    return grouped[PLAYER_AXES].mean().join(grouped.size().rename("matches")).reset_index()


def player_radar(profiles: pd.DataFrame, player: str) -> pd.DataFrame:
    # Rank against each era's selected players using only axes covered in both.
    available = profiles.loc[profiles["player"].eq(player), PLAYER_AXES].dropna(axis=1)
    axes = available.columns.tolist()
    ranked = profiles.groupby("era")[axes].rank(pct=True) * 100
    rows = []
    for index in available.index:
        for metric in axes:
            rows.append({"era": profiles.at[index, "era"], "label": label_of(metric),
                         "value": available.at[index, metric],
                         "percentile": ranked.at[index, metric]})
    return pd.DataFrame(rows)
