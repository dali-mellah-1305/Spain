"""The published CSVs must match the xG model and the reconstruction scripts."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import xg_model

PROCESSED = ROOT / "Data" / "processed"
RAW = ROOT / "Data" / "raw"


@pytest.fixture(scope="module")
def events():
    return pd.read_csv(PROCESSED / "spain_events.csv", low_memory=False)


def test_event_ids(events):
    assert events["event_id"].notna().all()
    assert events["event_id"].is_unique


def test_model_reproduces_published_xg(events):
    shots = events[events["event_type"].eq("shot")]
    penalties = shots["is_penalty"].eq(True)
    assert shots.loc[penalties, "xg_model"].eq(xg_model.PENALTY_XG).all()
    # StatsBomb coordinates are published at full precision, WhoScored ones are rounded.
    for source, tolerance in (("StatsBomb", 1e-4), ("WhoScored", 5e-4)):
        subset = shots[~penalties & shots["source"].eq(source)]
        expected = xg_model.predict(xg_model.load_model(), subset["x"], subset["y"],
                                    subset["is_header"].eq(True),
                                    subset["is_direct_free_kick"].eq(True))
        assert np.abs(expected - subset["xg_model"]).max() < tolerance


def test_xg_behaves_sensibly():
    model = xg_model.load_model()
    central, wide, far, header = xg_model.predict(
        model, [112, 112, 90, 112], [40, 60, 40, 40], [0, 0, 0, 1], [0, 0, 0, 0])
    assert central > header > far > 0
    assert central > wide


@pytest.mark.skipif(not (RAW / "wc2026").is_dir(), reason="run scripts/fetch_data.py first")
def test_rebuild_equals_published_files(tmp_path):
    import build_dataset

    rebuilt = dict(zip(("spain_matches", "spain_events"), build_dataset.build(RAW)))
    for name, frame in rebuilt.items():
        frame.to_csv(tmp_path / f"{name}.csv", index=False)
        pd.testing.assert_frame_equal(pd.read_csv(tmp_path / f"{name}.csv", low_memory=False),
                                      pd.read_csv(PROCESSED / f"{name}.csv", low_memory=False))
