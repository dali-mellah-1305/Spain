# Spain's Evolution: Luis Enrique → Luis de la Fuente

An event-level dataset and a Streamlit dashboard covering Spain's 25 matches at
UEFA Euro 2020, FIFA World Cup 2022, UEFA Euro 2024 and FIFA World Cup 2026.

## Quick start

```bash
pip install -r requirements.txt
streamlit run app/streamlit_app.py
```

The dashboard reads the two CSVs in `Data/processed/`, which are included, so
no data build is needed.

## Headline figures

| Per match | Luis Enrique (10 matches) | Luis de la Fuente (15 matches) |
|---|---:|---:|
| Record (W–D–L, before shootouts) | 3–6–1 | 14–1–0 |
| Pass share | 73.4% | 61.1% |
| Passes per 90 | 823 | 644 |
| Pass completion | 89.3% | 87.5% |
| Shots per 90 | 14.5 | 16.9 |
| Shots on target per 90 | 5.45 | 6.10 |
| Non-penalty xG per 90 (model) | 1.47 | 1.47 |
| Non-penalty xG per shot (model) | 0.103 | 0.087 |

Under De la Fuente, Spain has had less of the ball and taken more shots of lower
average quality, for the same total xG. The samples are small, and the squads
and opponents differ, so these are trends and not evidence of either manager's
effect. See [FINDINGS.md](FINDINGS.md) for the full analysis.

**Pass share** is Spain's passes divided by both teams' passes. It was called
"Possession" in earlier versions. It is not the possession time shown by
broadcasters, so the two figures should not be compared.

## Data sources

| Source | Tournaments | Spain matches |
|---|---|---:|
| [StatsBomb Open Data](https://github.com/statsbomb/open-data) | EURO 2020, World Cup 2022, EURO 2024 | 17 |
| [nlbair/wc2026-events](https://github.com/nlbair/wc2026-events) (WhoScored data collected by Noah Bair) | World Cup 2026 | 8 |

StatsBomb Open Data requires attribution and is for non-commercial use.

## Rebuild the dataset

```bash
pip install -r requirements-dev.txt
python scripts/fetch_data.py              # about 85 MB into Data/raw/ (not committed)
python scripts/build_dataset.py           # rewrites Data/processed/
python scripts/validate.py Data/processed # 19 consistency checks
```

| Script | Role |
|---|---|
| `scripts/fetch_data.py` | Downloads the source files, pinned to one commit of each repository. |
| `scripts/build_dataset.py` | Harmonises both providers and writes `spain_matches.csv` and `spain_events.csv`. |
| `scripts/xg_model.py` | Defines, applies, trains and evaluates the xG model. |
| `scripts/validate.py` | Checks the exported CSVs without modifying them. |

The [dataset dictionary](README_dataset.md) (in French) lists every column and
harmonisation rule.

## xG model

StatsBomb publishes its own xG, but no official value exists for World Cup 2026.
To compare eras, one model is applied to all 25 matches: a logistic regression on
distance, goal angle, log(1 + distance), headers and direct free kicks. It is
trained on the 3,968 non-penalty shots of the three StatsBomb tournaments.
Penalties are worth a fixed 0.7835.

```bash
python scripts/xg_model.py                # train, 5-fold cross-validation, comparison
```

| Metric | This model (cross-validated) | StatsBomb xG |
|---|---:|---:|
| Log-loss | 0.272 | 0.248 |
| AUC | 0.759 | – |
| Correlation with StatsBomb xG | 0.81 | – |

The original training script was lost. The coefficients in
`models/xg_model.json` were recovered from the published xG values, which they
reproduce to rounding. Retraining gives a close model, not an identical one
(0.002 xG difference per shot on average, 0.05 at most), so the published
coefficients stay in use unless you run `xg_model.py --write`.

## Known limits

- Ball carries exist only for the 17 StatsBomb matches. They are empty, not
  zero, for World Cup 2026.
- The two providers define tackles, interceptions, clearances and recoveries in
  similar but not identical ways.
- Individual playing time is unavailable. Player rates use full match duration.
- Matches decided on penalties count as draws. Shootout kicks are excluded from
  every statistic.

## Tests

```bash
python -m pytest -q
```

The test that compares a full rebuild with the published files runs only when
`Data/raw/` is present.

## Repository layout

| Path | Content |
|---|---|
| `app/` | Dashboard ([guide](app/README.md)) |
| `Data/processed/` | Current dataset |
| `models/` | xG coefficients |
| `scripts/` | Collection, reconstruction, xG model, validation |
| `tests/` | Dataset and dashboard tests |
| `FINDINGS.md` | Current analysis |
| `legacy/` | [Archived](legacy/README.md) first export and its analysis. Do not cite its figures. |
| `DASHBOARD_MIGRATION.md` | Before/after record of the move to the current dataset (in French) |
