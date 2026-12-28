"""Download the public source files needed to rebuild the dataset.

    python scripts/fetch_data.py [--raw-dir Data/raw] [--force]

StatsBomb Open Data supplies EURO 2020, World Cup 2022 and EURO 2024. Spain's
17 matches are kept whole. For the other fixtures of those tournaments only the
shots are kept, because they are used solely to train the xG model.
nlbair/wc2026-events supplies Spain's eight World Cup 2026 matches.

Both repositories are pinned to a commit so that a rebuild always starts from
the same bytes. Files already on disk are skipped.
"""
from __future__ import annotations

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RAW = ROOT / "Data" / "raw"

STATSBOMB_COMMIT = "4b73468fc5b0f1950f9f66fada70ad3a4f9327cb"
WC2026_COMMIT = "4674e5c674a852a60def48456d5bbfec0627932a"
STATSBOMB_URL = f"https://raw.githubusercontent.com/statsbomb/open-data/{STATSBOMB_COMMIT}/data"
WC2026_URL = f"https://raw.githubusercontent.com/nlbair/wc2026-events/{WC2026_COMMIT}/data/raw"

#: tournament code -> (StatsBomb competition id, season id)
STATSBOMB_TOURNAMENTS = {"EURO2020": (55, 43), "WC2022": (43, 106), "EURO2024": (55, 282)}

WC2026_FILES = [
    "wc2026_spain_vs_cabo_verde_2026-06-15_events.csv",
    "wc2026_spain_vs_saudi_arabia_2026-06-21_events.csv",
    "wc2026_uruguay_vs_spain_2026-06-27_events.csv",
    "wc2026_spain_vs_austria_2026-07-02_events.csv",
    "wc2026_portugal_vs_spain_2026-07-06_events.csv",
    "wc2026_spain_vs_belgium_2026-07-10_events.csv",
    "wc2026_france_vs_spain_2026-07-14_events.csv",
    "wc2026_spain_vs_argentina_2026-07-19_events.csv",
]


def make_session() -> requests.Session:
    session = requests.Session()
    retry = Retry(total=5, backoff_factor=1, status_forcelist=(429, 500, 502, 503, 504))
    session.mount("https://", HTTPAdapter(max_retries=retry, pool_maxsize=16))
    return session


def download(session: requests.Session, url: str) -> bytes:
    response = session.get(url, timeout=120)
    response.raise_for_status()
    return response.content


def save(path: Path, content: bytes) -> None:
    """Write through a temporary file, so an interrupted run leaves no partial file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + ".part")
    partial.write_bytes(content)
    partial.replace(path)


def fetch(raw_dir: Path, force: bool = False, workers: int = 8) -> None:
    session = make_session()

    def fetch_file(url: str, path: Path) -> None:
        if force or not path.exists():
            save(path, download(session, url))

    def fetch_shots(match_id: int, path: Path) -> None:
        if force or not path.exists():
            events = json.loads(download(session, f"{STATSBOMB_URL}/events/{match_id}.json"))
            shots = [event for event in events if event["type"]["name"] == "Shot"]
            save(path, json.dumps(shots, ensure_ascii=False).encode("utf-8"))

    jobs = []
    statsbomb = raw_dir / "statsbomb"
    for code, (competition, season) in STATSBOMB_TOURNAMENTS.items():
        index = statsbomb / "matches" / f"{code}.json"
        fetch_file(f"{STATSBOMB_URL}/matches/{competition}/{season}.json", index)
        for match in json.loads(index.read_text(encoding="utf-8")):
            match_id = match["match_id"]
            teams = {match["home_team"]["home_team_name"], match["away_team"]["away_team_name"]}
            jobs.append((fetch_shots, match_id, statsbomb / "shots" / f"{match_id}.json"))
            if "Spain" in teams:
                for kind in ("events", "lineups"):
                    jobs.append((fetch_file, f"{STATSBOMB_URL}/{kind}/{match_id}.json",
                                 statsbomb / kind / f"{match_id}.json"))
    for name in WC2026_FILES:
        jobs.append((fetch_file, f"{WC2026_URL}/{name}", raw_dir / "wc2026" / name))

    with ThreadPoolExecutor(workers) as pool:
        futures = [pool.submit(function, *args) for function, *args in jobs]
        for done, future in enumerate(futures, 1):
            future.result()
            if done % 25 == 0 or done == len(futures):
                print(f"{done}/{len(futures)} files ready")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW)
    parser.add_argument("--force", action="store_true", help="download again even if present")
    args = parser.parse_args()
    fetch(args.raw_dir, args.force)


if __name__ == "__main__":
    main()
