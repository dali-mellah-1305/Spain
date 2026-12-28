# Migration du dashboard Spain’s Evolution

Ce rapport retrace la migration initiale. Une mise à jour ultérieure a retiré de l’interface les filtres et la colonne de source, les encadrés de couverture et les sections réseau. Le bloc de filtres latéraux a ensuite été retiré en entier. Depuis, « Possession » est devenu « Pass share » (`pass_share`), l'ancien export a été archivé dans `legacy/` et les scripts de reconstruction ont été ajoutés. Les noms et chemins ci-dessous sont ceux de la migration initiale.

## Chiffres avant et après

L’avant correspond aux valeurs calculées par l’ancien dashboard à partir de `Data/clean/`. L’après utilise les CSV harmonisés. Les valeurs par 90 sont des moyennes de taux calculés match par match. Le ratio par tir est calculé sur les totaux hors penalty.

| Indicateur | Enrique avant | Enrique après | De la Fuente avant | De la Fuente après | EURO 2024 après |
|---|---:|---:|---:|---:|---:|
| Matchs | 10 | 10 | 15 | 15 | 7 |
| Possession | 54,2 % | 73,4 % | 55,6 % | 61,1 % | 58,4 % |
| Passes /90 | 823 | 823 | 633 | 644 | 598 |
| Réussite des passes | 89,3 % | 89,3 % | 87,6 % | 87,5 % | 87,5 % |
| Tirs /90 | 14,5 | 14,5 | 16,6 | 16,9 | 16,9 |
| Tirs cadrés /90 | 5,35 | 5,45 | 8,10 | 6,10 | 5,93 |
| npxG /90 | — | 1,47 | — | 1,47 | 1,40 |
| xG /90, penalties inclus | 1,78 | 1,71 | 1,62 | 1,52 | 1,40 |
| xG par tir avant, npxG par tir après | 0,117 | 0,103 | 0,098 | 0,087 | 0,082 |
| Centres /90 | 15,55 | 15,55 | 15,95 | 13,65 | 12,29 |
| Bilan avant les tirs au but | 4V–3N–3D | 3V–6N–1D | 14V–1N–0D | 14V–1N–0D | 7V–0N–0D |
| Taux de victoire | 40 % | 30 % | 93 % | 93 % | 100 % |

L’Overview indiquait **5** prolongations dans son texte, alors que l’ancienne table en marquait **7**. Le résultat harmonisé est **6**. Le bilan cumulé des deux ères affiché dans l’Overview passe de **18V–4N–3D** à **17V–7N–1D**. L’ancien xG total apparaît désormais sur Shooting sous le libellé **Model xG**. Le dashboard affiche le bilan en anglais, par exemple **3W–6D–1L** et **1–1 (pens)**.

Sur les 25 matchs, l’écart De la Fuente–Enrique est de **−12,3 points de possession** et **−21,8 % de passes /90**. En mode StatsBomb seul, il est de **−15,0 points** et **−27,4 %**. Les deux écarts se recalculent avec les filtres.

## Textes du dashboard réécrits

Les valeurs ci-dessous illustrent la sélection complète. Les nombres dans les textes affichés, les cartes et les infobulles sont calculés à partir de la sélection qui s’applique à chaque section.

| Page ou composant | Avant | Après |
|---|---|---|
| Start here, introduction | « Event-level data for all 25 matches … every pass, shot, carry and defensive action » | « Explore 25 matches at EURO 2020, World Cup 2022, EURO 2024, World Cup 2026, using one set of match and event definitions across both eras. » |
| Start here, passes | « The clearest change in the whole dataset — the same share of the ball, moved with far fewer touches » | « Possession 73.4% → 61.1% (−12.3 pts). Passes per 90 823 → 644 (−21.8%). » |
| Start here, tirs | « More shots, each one worth less — the counterweight to the improved results » | Les cartes « Shots », « Model non-penalty xG » et « Non-penalty xG per shot » montrent respectivement les volumes, la production hors penalty et la qualité moyenne. |
| Start here, bilan | « 14W–1D–0L under De la Fuente, against 40% before » | « 14W–1D–0L under Luis de la Fuente ». La carte montre **93 %** et l’écart **+63,3 pts**. La chronologie Enrique montre **3W–6D–1L**. |
| Start here, chronologie | « Chronological, one pill per match. The record is the part of this comparison that moved most … » | « One score pill per match in date order. Hover for the opponent and shootout score. » |
| Start here, guide | « Dense circulation, central buildup, 40% win rate », « fewer passes, wider play, two trophies », « The proxy, what it does and does not say … » | « Explore Spain’s EURO 2020 and World Cup 2022 campaigns », « Explore Spain’s EURO 2024 and World Cup 2026 campaigns », « See how Spain’s share of attempted passes varied by match ». Le guide Passing décrit les cartes individuelles et le guide Players les joueurs ayant des événements sous les deux managers. |
| Start here, provenance | « Cleaning & validation », « the cleaning pass reconciles what can be reconciled » | « StatsBomb Open Data covers 17 matches. nlbair/wc2026-events supplies 8 WhoScored matches. The harmonised dataset uses a shared pitch and match definitions. » |
| Overview, prolongations | « Per-90 throughout, normalised for the five matches that went to extra time. » | « Compare results and match averages. 6 of the 25 selected matches went to extra time. Per-90 figures use each match’s recorded duration. » |
| Overview, possession et volume | « A proxy, not the broadcast stat », « Fewer touches for the same share of the ball », « Completion barely moves — the change is volume, not accuracy » | « Possession (pass share) », puis les écarts calculés de possession et de passes par 90. Le taux de réussite et son écart en points sont affichés sur la carte « Pass completion ». |
| Overview, tirs cadrés | « The largest favourable move in the dataset » | La carte « Shots on target » affiche **6,1 /90** et **+11,9 %**. Shooting affiche les deux valeurs comparables. |
| Overview, xG | « Chances created, model-estimated for World Cup 2026 », « Average quality of each attempt — the counterweight » | « Model non-penalty xG » et « Non-penalty xG per shot ». La note « xG coverage » explique la couverture du modèle et des valeurs officielles. |
| Overview, graphiques | « These metrics run from 823 passes per 90 down to 0.098 xG per shot … », « Green is a favourable move … » | « Each row has its own scale. The labels show the values in their original units. » et « Rates change in percentage points. Other metrics use relative percentages. » |
| Overview, dispersion | « With 10 and 15 observations the spread matters as much as the mean » | « Each dashed line shows an era’s mean for the selected metric. » La note d’échantillon donne séparément les nombres de matchs sélectionnés. |
| Overview, résultats | Le tableau montrait le score, un résultat influencé par les tirs au but et une colonne de ville. | « Scores and results are recorded before shootouts. Shootout scores are shown separately. » Le tableau présente aussi la source et le lieu fourni par le CSV. |
| Luis Enrique, introduction | « Ten matches … 823 attempted passes per 90 … Four wins in ten. » | « 10 selected matches · 3W–6D–1L · 30% wins · 3 decided on penalties. » |
| Luis Enrique, tournois | « The 2022 side passed even more (912 per 90 against 764) and shot far less (11.3 per 90 against 16.6) … » | « Tournament profile ». Chaque carte calcule le bilan, le score cumulé, les passes et les tirs par 90 sur le tournoi sélectionné. |
| Luis de la Fuente, introduction | « Fifteen matches, fourteen wins, one draw, no defeats — and two trophies. Pass volume falls 23% … while the share of possession barely moves. » | « 15 selected matches · 14W–1D–0L · 93% wins · 0 decided on penalties. » Les cartes de possession et de passes affichent leurs écarts comparables quand les deux ères sont sélectionnées. |
| Luis de la Fuente, tournois | « EURO 2024 and the 2026 World Cup differ mainly in pass volume (598 per 90 against 664) while shot volume holds almost level (16.9 against 16.4). » | Les cartes « Tournament profile » calculent les valeurs de chaque tournoi. Les limites de couverture xG et conduites sont indiquées après les cartes principales. |
| Pages managers, comparaison | « Each change is measured against [the other manager]’s matches over the whole dataset … » | La section montre la sélection locale. Les écarts utilisent les matchs de l’autre manager qui correspondent aux filtres actifs. |
| Passing, titre et introduction | « The same share of the ball, far fewer touches » et la description d’une baisse de 23 % pour un proxy quasi stable. | « Pass volume, completion and progression » et « Compare how often Spain passed, how many passes it completed and where those passes moved the ball. » La note affiche possession et volume calculés. |
| Passing, progression | « Passes into the final third fall further — 30%. But progressive passes fall only 9% … » | Les cartes et graphiques donnent les écarts calculés pour la progression et les entrées. Le texte commun affiche les changements mesurés de possession et de volume de passes. |
| Passing, volume et types | « Share played forward », « Five most common types, as a share of each era’s passes », « Passes flagged as crosses » | « Completed across the selection », « Passes by phase of play » et « Crosses excluding corners ». |
| Passing, origines | « Luis Enrique’s passes concentrate through the central channel in Spain’s own half … » | « Share of the selected passes in each era. » Les cartes changent avec la sélection. |
| Passing et pages managers, réseaux | « This needs the pass recipient, which only the StatsBomb source logs … available for the 17 … matches » | « The harmonised events give the passer and the pass location. A player-to-player network requires the recipient, which these files omit. » Les cartes d’origine et les cartes de passes restent disponibles. |
| Shooting, titre et introduction | « More shots, each one worth less », « Shots rise 15% and shots on target 51% … xG per shot falls from 0.123 to 0.097 » | « Shot volume and chance quality ». La note affiche **14,5 → 16,9** tirs /90, **5,45 → 6,10** tirs cadrés /90 et **0,103 → 0,087** npxG par tir. |
| Shooting, qualité et précision | « The largest favourable change in the dataset » et « Volume and accuracy both rose … consistent with shooting more often from range » | La note « Volume and chance quality » affiche les trois comparaisons calculées. L’interface affiche le taux de tirs cadrés et les distances du groupe sélectionné. |
| Shooting et pages managers, cartes | « Marker area is the shot’s xG » et « A dashed outline marks a shot whose xG is model-estimated rather than official » | « Marker size uses the common xG model. Filled markers are goals. Dashed outlines mark shots with model estimates only. » |
| Shooting, buts et xG | « The gap between the pair is finishing above or below the chance quality. » | « Cumulative model xG and goals from shots. Own goals are excluded from this comparison. » |
| Shooting, type / distance / résultats | « On the common 0-100 pitch, scaled to metres », « Open play, penalties and free kicks … », « vocabularies harmonised … by the cleaning pass » | « StatsBomb pitch units », catégories « Penalty », « Direct free kick » et « Other », et « Shot outcomes » pour les issues harmonisées. |
| Possession, titre et introduction | « The same ball, held differently », « Possession is the metric that barely moves — 54.2% to 55.6% » | « Spain’s share of the passes » et « Compare Spain’s share of attempted passes across match selections and see how it relates to shooting, progression and goals. » |
| Possession, ratio | « How many passes each point of possession costs » et « Same share of the ball, roughly … fewer passes to hold it » | « Opponent passes » par 90 et la note dynamique de possession et de volume. Le tableau montre les passes des deux équipes. |
| Possession, corrélations | « A flat cloud means possession and the outcome move independently — which is broadly what this dataset shows » et « A correlation over 10 or 15 matches is not a finding … » | « Each point shows Spain’s possession share and the selected metric for one match. » Les corrélations calculables s’accompagnent de la note d’échantillon. |
| Possession, zones | « These are all on-ball events — passes, carries and defensive actions together » | « Passes and selected defensive events mapped as a share of each era’s events. » La note de couverture précise que la carte utilise les familles disponibles dans les deux sources. |
| Final third, titre et introduction | « Fewer entries, more carried in », « Passes into the final third fall 30% … Progressive carries rose 21% as progressive passes fell 9% » | « How Spain reaches dangerous areas » et « Compare completed entries into the final third and box. The progression section uses matches with both passing and carry data. » |
| Final third, progression | « Individual ball-carrying replaced some of the short combination play », « That is 17 of 25 matches at most » | « Rates use the same matches for passes and carries in each era. » Les cartes de couverture comptent les matchs sélectionnés et le tableau affiche des taux par 90. |
| Final third, canal | « The pitch y-axis runs 0 … to 100 » | « Share of each era’s selected entries ». Les zones suivent la largeur 80 du repère StatsBomb. |
| Players, titre et introduction | « Fourteen players bridge both eras », « 14 players appear under both managers, 14 only under Luis Enrique and 18 only under Luis de la Fuente » | « Who played under each manager? » Les cartes comptent, pour la sélection complète, **14** joueurs communs, **14** exclusivement sous Enrique et **18** exclusivement sous De la Fuente. |
| Players, prudence | « More than half the squad changed … including the arrival of a generational wide forward » | La note affiche la taille des échantillons sélectionnés et rappelle que l’effectif, les adversaires et les tours influencent la comparaison. |
| Players, temps de jeu | « Per-90 figures aggregated from the player’s own minutes » et « 180+ minutes under one manager » | « Each rate is the average of the player’s match event counts scaled to 90 minutes using the full duration of each match in which they recorded an event. Individual playing time is unavailable. » Le classement du radar compare les joueurs de l’ère sélectionnée. |
| Note possession commune | « Share of possession chains for the 17 StatsBomb matches, share of on-ball touches for the 8 WC 2026 matches » | « Possession is Spain’s share of both teams’ attempted passes. The same definition is used for every match. » |
| Note xG commune | « World Cup 2026 has no official xG. Those shots use a distance/angle logistic model … » | « Era comparisons use the same shot model for every match. Official StatsBomb xG is shown where available. World Cup 2026 shots are marked as model estimates. » |
| Note conduites commune | « The 8 WC 2026 matches are absent from carry figures, not zero » | « Ball carry data is available for StatsBomb matches. World Cup 2026 has no carry data. » La note précise combien de matchs sélectionnés sont couverts. |
| Note échantillon commune | « 10 matches against 15 is a small, unequal sample … » | « Selected sample: 10 matches under Luis Enrique and 15 under Luis de la Fuente. Unequal samples, opponents, squads and tournament stages can shape these differences. Treat them as trends across two periods. The data cannot isolate the effect of either manager. » |
| Note défense | Aucune note commune. | « The providers use similar definitions for tackles won, interceptions, clearances and recoveries. Compare these figures with caution. » |

## Fichiers

| Fichier | Changement |
|---|---|
| `Data/processed/spain_matches.csv` | CSV harmonisé fourni, déplacé de `Data/` avec son contenu d’origine. |
| `Data/processed/spain_events.csv` | CSV harmonisé fourni, déplacé de `Data/` avec son contenu d’origine. |
| `src/clean_data.py` → `legacy/clean_data.py` | Ancien pipeline archivé hors de l’application. |
| `app/home.py` | Accueil filtré, résultats et provenance actualisés. |
| `app/pages/1_Overview.py` | Comparaisons harmonisées, écarts en points et scores avec séances de tirs au but. |
| `app/pages/2_Luis_Enrique.py` | Introduction et cartes dynamiques déléguées à la page partagée. |
| `app/pages/3_Luis_de_la_Fuente.py` | Même intégration pour les matchs de De la Fuente. |
| `app/pages/4_Passing.py` | Indicateurs natifs, cartes filtrées et explication de la couverture des réseaux. |
| `app/pages/5_Shooting.py` | Modèle commun, ratio hors penalty et marquage des estimations. |
| `app/pages/6_Possession.py` | Part des passes, chronologie et analyse des sélections. |
| `app/pages/7_Final_Third.py` | Entrées natives et comparaison en per-90 sur les matchs couverts. |
| `app/pages/8_Players.py` | Effectifs et comparaisons issus des événements sélectionnés. |
| `app/utils/charts_mplsoccer.py` | Repère StatsBomb natif et marquage des tirs à xG estimé. |
| `app/utils/charts_plotly.py` | Schéma harmonisé et affichage des unités de variation. |
| `app/utils/config.py` | Notes de provenance et de prudence partagées. |
| `app/utils/data_loader.py` | Deux lectures CSV mises en cache. |
| `app/utils/era_page.py` | Statistiques, tournois et cartes filtrés pour chaque manager. |
| `app/utils/filters.py` | Filtres partagés avec sélection persistante et mode StatsBomb seul. |
| `app/utils/metrics.py` | Moyennes par match, ratios, bilans et profils joueurs. |
| `app/utils/ui.py` | Pastilles de score, indications en points et écarts neutres pour le style. |
| `scripts/validate.py` | 18 contrôles locaux de cohérence du jeu de données exporté. |
| `tests/test_metrics.py` | Régression des valeurs affichées, des prolongations et de la navigation filtrée. |
| `README.md` | Lien vers le dataset courant et statut historique de l’ancien export. |
| `app/README.md` | Lancement, validation et fonctionnement de la version harmonisée. |
| `DASHBOARD_MIGRATION.md` | Chiffres avant/après, relevé des textes et inventaire de la migration. |

## Vérification et limites

- `python scripts/validate.py data/processed` donne **18/18**. Le script de validation d’origine était absent de ce checkout, comme les scripts de reconstruction `build_dataset.py` et `fetch_sb.py`. Les contrôles livrés vérifient directement les CSV fournis.
- `python -m pytest -q` donne **6 tests réussis** et vérifie les chiffres affichés et la persistance de la sélection. Les neuf pages ont été exécutées par Streamlit AppTest en sélection StatsBomb seule et parcourues via une session WebSocket sur le serveur local Streamlit.
- Le serveur a répondu sur `127.0.0.1:18501`. L’accès au navigateur était indisponible, donc le rendu visuel interactif reste à contrôler.
- Les CSV omettent les destinataires de passes et les minutes individuelles. La section réseau l’indique et les statistiques joueurs utilisent les minutes des matchs dans lesquels un joueur a un événement enregistré.

