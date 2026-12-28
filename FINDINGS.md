# Spain’s evolution under Luis Enrique and Luis de la Fuente

Spain attempted **179 fewer passes per 90 minutes** under Luis de la Fuente while taking **2.4 more shots**. The extra attempts brought almost no change in expected goals from non-penalty shots. Spain also conceded fewer goals despite allowing more shots.

This comparison covers Spain’s 25 matches across four tournaments. Luis Enrique coached the 10 matches at EURO 2020 and the 2022 World Cup. Luis de la Fuente coached the 15 at EURO 2024 and the 2026 World Cup.

## Tournament breakdown

| Tournament | Matches | Pass share | Passes /90 | Shots /90 | On target /90 | Non-penalty xG /90 | Goals for–against |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| EURO 2020 | 6 | 72.1% | 763.7 | 16.6 | 6.29 | 1.85 | 13–6 |
| World Cup 2022 | 4 | 75.3% | 911.8 | 11.3 | 4.19 | 0.92 | 9–3 |
| EURO 2024 | 7 | 58.4% | 597.5 | 16.9 | 5.93 | 1.40 | 15–4 |
| World Cup 2026 | 8 | 63.5% | 684.2 | 16.9 | 6.25 | 1.53 | 14–1 |

## Six findings

### 1. Spain made fewer passes and accounted for a smaller share of all passes

Pass attempts fell from **822.9 to 643.7 per 90** (−21.8%). Spain’s share of both teams’ attempts dropped from **73.4% to 61.1%** (−12.3 percentage points). Pass completion changed less, from 89.3% to 87.5%.

The decline was already visible at EURO 2024, where Spain averaged 597.5 passes per 90. StatsBomb covered that tournament and both Luis Enrique tournaments, so the change predates the switch in data provider.

### 2. The biggest drop in passing came before the penalty area

| Completed passes per 90 | Luis Enrique | Luis de la Fuente |
| --- | ---: | ---: |
| Progressive passes | 43.5 | 40.7 |
| Entries into the final third | 63.7 | 46.6 |
| Entries into the penalty area | 12.4 | 11.3 |

Spain made about 17 fewer passes into the final third per 90, yet the difference in passes into the box was only about one. These counts can overlap. Measuring how often a final-third entry led to a box entry would require following individual possessions.

### 3. More shots reached the target because Spain shot more often

Shots rose from **14.5 to 16.9 per 90**, and shots on target rose from **5.45 to 6.10**. Across all attempts, the share on target was almost unchanged at **37.0% versus 36.5%**. The small difference in accuracy gives little support to a claim of improved shooting precision.

The tournament breakdown matters here. Spain already averaged 16.6 shots per 90 at EURO 2020. The low figure at the 2022 World Cup (11.3) pulls down Luis Enrique’s average.

### 4. The average chance was worth less, but total non-penalty threat held steady

Non-penalty expected goals (npxG) per shot fell from **0.103 to 0.087**. The additional attempts offset that decline, leaving both teams at **1.47 npxG per 90** after rounding. Including penalties changes the comparison to 1.71 versus 1.52 model xG per 90.

### 5. Opponents took more shots but generated less non-penalty xG

Opposition shots rose from **5.30 to 7.65 per 90**, while opposition npxG fell from **0.70 to 0.60 per 90**. The later tournaments differed considerably. Spain allowed 0.86 npxG per 90 at EURO 2024 and only 0.37 at the 2026 World Cup.

Spain also made more clearances (10.7 to 15.8 per 90) and fewer interceptions (9.1 to 7.3). Those counts alone cannot establish how deep Spain defended.

### 6. Spain won more often before shootouts

| Manager | W–D–L | Win rate | Goals for–against |
| --- | ---: | ---: | ---: |
| Luis Enrique | 3–6–1 | 30.0% | 22–9 |
| Luis de la Fuente | 14–1–0 | 93.3% | 29–5 |

Spain conceded five goals in the later 15 matches, compared with nine in the earlier 10. A match level after extra time counts as a draw regardless of who advanced. Shootout kicks are excluded from goals and shots.

These results describe two small samples. Opponents, players and time spent leading or trailing varied across tournaments. The comparison cannot isolate the manager’s effect or establish that reducing pass volume caused more wins.

## How to reproduce the comparison

Use [the match table](Data/processed/spain_matches.csv) and group by `era` or `tournament`. The [event table](Data/processed/spain_events.csv) provides the underlying actions. See the [dataset definitions](README_dataset.md) and [dashboard migration notes](DASHBOARD_MIGRATION.md) for counting rules and changes from the original export.

- **Per 90** — Calculate `90 × value / minutes` for each match, then average those rates. Each match receives equal weight. The table uses 90 minutes for regulation and 120 for extra time.
- **Pass share** — Average `possession_pass_share` across matches. This estimates possession from pass attempts. It does not measure time on the ball.
- **Shot accuracy** — Divide total `shots_on_target` by total `shots`. Blocked shots do not count as on target.
- **Chance quality** — Divide total `npxg_model` by total `np_shots`. Use the same model for both eras and the `opp_` columns for opponents.
- **Coverage** — StatsBomb covers the first 17 matches. WhoScored via nlbair/wc2026-events covers the final eight. Carries are unavailable for 2026, so a full-era comparison of ball carrying would be misleading.
