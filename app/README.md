# Spain's Evolution — Streamlit dashboard

Nine pages compare Spain under Luis Enrique and Luis de la Fuente. The
dashboard reads `Data/processed/spain_matches.csv` and
`Data/processed/spain_events.csv`. See the [dataset dictionary](../README_dataset.md)
for the harmonised definitions.

## Run and verify

```bash
pip install -r app/requirements.txt
streamlit run app/streamlit_app.py
python scripts/validate.py Data/processed
python -m pytest -q
```

Running the tests requires `requirements-dev.txt`. The dashboard reads the two bundled CSVs
once per Streamlit cache lifetime. It needs no data build at startup.

## Modules

| Module | Responsibility |
|---|---|
| `utils/config.py` | Labels, design tokens and coverage wording. |
| `utils/data_loader.py` | Cached CSV reads and parsing of dates and flags. |
| `utils/filters.py` | Match and event views for each page. |
| `utils/metrics.py` | Per-90 rates, summaries and comparison tables. |
| `utils/charts_mplsoccer.py` | Shot maps, heatmaps, pass maps and entry maps. |
| `utils/charts_plotly.py` | Interactive comparisons, trends and distributions. |
| `utils/ui.py` | Styles, KPI cards, score pills and tables. |
| `utils/era_page.py` | Shared layout for the two manager pages. |

## Pages

| Page | Coverage |
|---|---|
| Start here | Selected headline figures and results. |
| Overview | Side-by-side metrics, trends and match results. |
| Luis Enrique | Selected matches from EURO 2020 and World Cup 2022. |
| Luis de la Fuente | Selected matches from EURO 2024 and World Cup 2026. |
| Passing | Volume, completion, progression, origins and pass maps. |
| Shooting | Shot maps, model xG, official xG and shooters. |
| Pass share | Share of all attempted passes, distributions and relationships with other metrics. |
| Final third | Entries into the final third and the box, plus passes and carries. |
| Players | Player continuity and events per 90 match minutes. |

## Navigation

The sidebar opens the dashboard pages. The manager pages show the matches
from their respective tenures. The comparison pages cover the full dataset.

## 5. Charting rules

The app renders on a **dark surface** (`#0d0d0d` page, `#1a1a19` cards). Every
colour is the dark-mode step of its hue, re-stepped for that band and validated
as a set against this surface — not a light value dimmed.

**Hue means era, everywhere.** Luis Enrique is blue `#3987e5`, Luis de la Fuente
is orange `#d95926`, in every chart on every page. Tournaments never get their
own hue — a tournament is a position in time, so it sits on the x-axis and takes
its era's colour. That keeps the app to a single two-colour categorical scale,
which clears the colour-vision separation gates on the all-pairs test (ΔE 26.8
CVD / 31.8 normal), not just the adjacent-pairs one. Spain red (`#e2213a`, a
lighter step than the flag's `#c60b1e`, which sits under 3:1 on this surface) is
chrome only and is never a series colour, so nothing in the interface can be
mistaken for data.

Two consequences of the dark surface worth noting: the sequential ramps run
**dark → bright** rather than light → dark, so the step nearest zero recedes
toward the surface; and in-bar percentage labels take their ink from each
segment's own luminance rather than being fixed to white, because the dark
palette's yellow and magenta steps are light enough that white on them lands
near 3:1.

The four theme values in `.streamlit/config.toml` must stay in step with the
tokens in `utils/config.py` — Streamlit paints its own widgets from the former,
the custom stylesheet paints everything else, and a mismatch shows as cards that
do not sit on their own background.

Composition charts (pitch thirds, entry channels, shot outcomes) draw their
segments from `SEGMENT_SERIES`, which skips the two era hues: a blue segment
meaning "right flank" inside a bar labelled "Luis Enrique" would fight the one
colour rule the app has.

Other rules held throughout: one y-axis, never two; a legend whenever two or more
series are drawn, plus direct labels; every chart ships a table view of the frame
it was built from (`ui.table_view`) as the accessible route to the same values.
On this surface every era and segment colour reaches 3:1, which the light-mode
steps could not manage for three of the segment hues.

Chart titles are drawn as paper-space annotations, not with `layout.title`:
Plotly anchors its own title against the figure container, and on a short figure
with a two-line title it places the first line above the top edge where it is
clipped — `automargin` does not rescue it. `_finish()` lays out the band above
the plot area explicitly instead (legend nearest the plot, then subtitle, then
title) and sizes the top margin from what that band actually contains.

The comparison bars scale each row to its own larger value and label the
actual magnitudes. Changes in rates use percentage points and other changes
use relative percentages. Style deltas use neutral colours.

Pitch charts take `x`, `y`, `end_x`, and `end_y` in the StatsBomb 120×80
coordinate system supplied by the CSV. All pitches use `pitch_type="statsbomb"`.

## Metric definitions and coverage

- Per-90 metrics use `value * 90 / minutes` and average the match rates.
- Pass share is Spain's share of both teams' attempted passes, not possession time. Knockout matches level before
  a shootout count as draws, with the shootout shown separately.
- Cross-era xG uses the common model. Non-penalty xG per shot is total model
  non-penalty xG divided by total non-penalty shots. Official StatsBomb xG
  appears where available. Model-only shots have dashed markers.
- Carries use the StatsBomb fixtures with coverage. Defensive action
  definitions are similar across providers and warrant caution.
- The harmonised event schema omits pass recipients and player playing time.
  Player profiles use full match duration for matches with player events.
- Unequal samples, opponents and squads limit conclusions about either
  manager’s effect.

## Deploy

Set the Streamlit entry point to `app/streamlit_app.py`. Deploy the two
files in `Data/processed/` alongside the app and install
`app/requirements.txt`.
