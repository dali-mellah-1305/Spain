"""The shot model behind the ``xg_model`` column.

A logistic regression gives the probability that a non-penalty shot is scored:

    distance    distance to the centre of the goal (StatsBomb units, 120x80)
    angle       angle subtended by the goal mouth, in degrees
    log_dist    log(1 + distance)
    header      1 for a header
    free_kick   1 for a direct free kick

Penalties are not modelled: each one is worth PENALTY_XG.

    python scripts/xg_model.py           train, cross-validate, compare
    python scripts/xg_model.py --write   also replace models/xg_model.json

The coefficients in ``models/xg_model.json`` are the ones behind the published
dataset. The original training script was lost, so they were recovered by
fitting this formula to the published values: it reproduces them to rounding.
Retraining gives a close model, not an identical one: about 0.002 xG per shot on
average, and up to 0.05 on the most extreme shots (the script prints both). Use --write only if you accept new xG values, then rebuild.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "models" / "xg_model.json"
DEFAULT_RAW = ROOT / "Data" / "raw"

PENALTY_XG = 0.7835
GOAL_X, GOAL_Y, GOAL_WIDTH = 120.0, 40.0, 8.0
FEATURES = ["distance", "angle", "log_dist", "header", "free_kick"]


def shot_features(x, y, header, free_kick) -> np.ndarray:
    """One row per shot, columns in the order of FEATURES."""
    dx = GOAL_X - np.asarray(x, dtype=float)
    dy = np.asarray(y, dtype=float) - GOAL_Y
    distance = np.hypot(dx, dy)
    # arctan2 returns the obtuse angle directly for shots inside the goal circle.
    angle = np.degrees(np.arctan2(GOAL_WIDTH * dx,
                                  dx ** 2 + dy ** 2 - (GOAL_WIDTH / 2) ** 2))
    return np.column_stack([distance, angle, np.log1p(distance),
                            np.asarray(header, dtype=float),
                            np.asarray(free_kick, dtype=float)])


def load_model(path: Path = MODEL_PATH) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def predict(model: dict, x, y, header, free_kick) -> np.ndarray:
    """Scoring probability of non-penalty shots."""
    weights = np.array([model["coefficients"][name] for name in FEATURES])
    logit = shot_features(x, y, header, free_kick) @ weights + model["intercept"]
    return 1 / (1 + np.exp(-logit))


def load_training_shots(raw_dir: Path) -> pd.DataFrame:
    """Non-penalty shots of every EURO 2020, World Cup 2022 and EURO 2024 match."""
    rows = []
    for path in sorted((raw_dir / "statsbomb" / "shots").glob("*.json")):
        for event in json.loads(path.read_text(encoding="utf-8")):
            shot = event["shot"]
            if shot["type"]["name"] == "Penalty":
                continue
            rows.append({
                "x": event["location"][0], "y": event["location"][1],
                "header": shot["body_part"]["name"] == "Head",
                "free_kick": shot["type"]["name"] == "Free Kick",
                "goal": shot["outcome"]["name"] == "Goal",
                "xg_statsbomb": shot["statsbomb_xg"],
            })
    if not rows:
        raise FileNotFoundError(f"No shots in {raw_dir}. Run scripts/fetch_data.py first.")
    return pd.DataFrame(rows)


def train(shots: pd.DataFrame) -> tuple[dict, dict]:
    """Fit on all shots. Return the model and its 5-fold cross-validated scores."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import log_loss, roc_auc_score
    from sklearn.model_selection import cross_val_predict

    features = shot_features(shots["x"], shots["y"], shots["header"], shots["free_kick"])
    goals = shots["goal"].astype(int)
    estimator = LogisticRegression(C=1.0, max_iter=5000)
    held_out = cross_val_predict(estimator, features, goals, cv=5, method="predict_proba")[:, 1]
    estimator.fit(features, goals)
    scores = {
        "shots": len(shots),
        "log_loss": log_loss(goals, held_out),
        "log_loss_statsbomb": log_loss(goals, shots["xg_statsbomb"]),
        "auc": roc_auc_score(goals, held_out),
        "correlation_with_statsbomb": float(np.corrcoef(held_out, shots["xg_statsbomb"])[0, 1]),
    }
    model = {"coefficients": dict(zip(FEATURES, estimator.coef_[0].tolist())),
             "intercept": float(estimator.intercept_[0])}
    return model, scores


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW)
    parser.add_argument("--write", action="store_true",
                        help="replace the published coefficients with the retrained ones")
    args = parser.parse_args()

    shots = load_training_shots(args.raw_dir)
    model, scores = train(shots)
    for name, value in scores.items():
        print(f"{name:28} {value:.4f}" if isinstance(value, float) else f"{name:28} {value}")
    columns = [shots[name] for name in ("x", "y", "header", "free_kick")]
    gap = np.abs(predict(model, *columns) - predict(load_model(), *columns))
    print(f"gap with {MODEL_PATH.name}: mean {gap.mean():.4f}, max {gap.max():.4f}")
    if args.write:
        model["note"] = "Retrained with scripts/xg_model.py --write"
        MODEL_PATH.write_text(json.dumps(model, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {MODEL_PATH}")


if __name__ == "__main__":
    main()
