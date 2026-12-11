import re
import sys
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app"
sys.path.insert(0, str(APP))

from utils import config as C, data_loader as dl, metrics as M


METRICS = ["possession_pass_share", "passes_per90", "pass_completion",
           "shots_per90", "npxg_model_per90"]
EXPECTED = [
    ("pages/2_Luis_Enrique.py", [73.4, 823, 89.3, 14.5, 1.47], "3W–6D–1L"),
    ("pages/3_Luis_de_la_Fuente.py", [61.1, 644, 87.5, 16.9, 1.47], "14W–1D–0L"),
]
KPI = re.compile(r'<span class="lab">([^<]+)</span><span class="val">([\d.,]+)')


def kpis(at):
    return {label: float(value.replace(",", ""))
            for element in at.markdown for label, value in KPI.findall(element.value)}


def page_text(at):
    return "\n".join(item.value for item in at.markdown)


@pytest.mark.parametrize("page,expected,record", EXPECTED)
def test_displayed_headline_metrics(page, expected, record):
    at = AppTest.from_file(str(APP / "streamlit_app.py"), default_timeout=30).run()
    at.switch_page(page).run()
    assert not at.exception
    assert record in page_text(at)
    displayed = kpis(at)
    actual = [displayed[M.label_of(metric)] for metric in METRICS]
    assert actual == pytest.approx(expected, abs=0.1)


def test_euro_2024_profile():
    matches = dl.load_matches()
    profile = M.tournament_profile(M.with_per90(matches), METRICS).set_index("tournament")
    assert profile.loc["EURO2024", METRICS].tolist() == pytest.approx(
        [58.4, 597.5, 87.5, 16.9, 1.40], abs=0.1
    )
    record = M.record(matches[matches["tournament"].eq("EURO2024")])
    assert M.record_text(record) == "7W–0D–0L"


def test_shootouts_per90_and_xg_aggregation():
    matches = dl.load_matches()
    stats = M.with_per90(matches)
    assert stats.loc[stats["extra_time"], "shots_per90"].tolist() == pytest.approx(
        (stats.loc[stats["extra_time"], "shots"] * 90 / 120).tolist()
    )
    assert matches["extra_time"].sum() == 6

    with_scores = M.with_scorelines(matches)
    shootouts = with_scores[with_scores["shootout"].notna()]
    assert set(shootouts["result"]) == {"D"}
    switzerland = shootouts[shootouts["opponent"].eq("Switzerland")].iloc[0]
    assert switzerland["scoreline"] == "1–1 (pens)"
    assert switzerland["penalty_score"] == "3–1 (won)"

    comparison = M.era_comparison(stats, ["possession_pass_share", "npxg_per_shot"])
    indexed = comparison.set_index("metric")
    assert indexed.loc["possession_pass_share", "change_unit"] == " pts"
    assert indexed.loc["possession_pass_share", "change"] == pytest.approx(-12.2694, abs=0.0001)
    assert pd.isna(indexed.loc["possession_pass_share", "higher_is_better"])
    for era in C.ERAS:
        group = matches[matches["era"].eq(era)]
        actual = indexed.loc["npxg_per_shot", era]
        assert actual == pytest.approx(group["npxg_model"].sum() / group["np_shots"].sum())
    assert matches.loc[matches["source"].eq("WhoScored"), "carries"].isna().all()


def test_all_pages_without_sidebar_filters():
    at = AppTest.from_file(str(APP / "streamlit_app.py"), default_timeout=30).run()
    assert kpis(at)["Selected matches"] == 25

    for page in (None, *sorted((APP / "pages").glob("*.py"))):
        if page:
            at.switch_page(f"pages/{page.name}").run()
        assert not at.exception, page
        assert not at.sidebar.toggle
        assert not at.sidebar.selectbox
        assert not at.sidebar.multiselect
        assert not at.sidebar.caption
        text = page_text(at)
        for removed in ("StatsBomb", "WhoScored", "The data underneath",
                        "Passing networks", "How the ball travelled between players",
                        "Carry coverage", "Defensive actions", "xG coverage",
                        "Squad and manager changes"):
            assert removed not in text, (page, removed)
        assert not re.search(r"\bnan\b", text, flags=re.IGNORECASE), page
        if page and page.name == "1_Overview.py":
            assert "Source" not in at.dataframe[-1].value.columns
