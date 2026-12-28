# Dataset Espagne 2021-2026 — fusionné et harmonisé

25 matchs de l'Espagne : EURO 2020, CDM 2022, EURO 2024 (StatsBomb Open Data, 17 matchs) + CDM 2026 (nlbair/wc2026-events, données WhoScored, 8 matchs).

| Fichier | Contenu |
|---|---|
| `spain_matches.csv` | 1 ligne par match (25), résultat + métriques Espagne et adversaire (`opp_*`) |
| `spain_events.csv` | 55 508 événements des deux équipes, schéma unique |
| `scripts/fetch_data.py` | Télécharge les fichiers sources |
| `scripts/build_dataset.py` | Reconstruit les deux CSV depuis les sources |
| `scripts/xg_model.py` | Modèle xG : application, entraînement, évaluation |
| `scripts/validate.py` | 19 contrôles automatiques (tous passent) |

## Règles d'harmonisation (identiques pour les deux sources)

| Sujet | Règle |
|---|---|
| Coordonnées | Repère StatsBomb 120×80, chaque équipe attaque de gauche à droite. Opta converti avec `mplsoccer.Standardizer` (cale les surfaces et points de penalty, pas un simple ×1,2). |
| Tirs au but | Supprimés de tous les événements et de toutes les stats. Gardés à part : `shootout`, `shootout_for`, `shootout_against`. |
| Minutes | `minutes` = 90, ou 120 si prolongation. Jamais la durée réelle. Par 90 = `valeur * 90 / minutes`. |
| Score / résultat | Score après 120'. Un match gagné aux tirs au but est un **nul** (`result = D`). |
| Pass share | `pass_share` = passes de l'équipe / passes des deux équipes (méthode Opta). Ce n'est pas un temps de possession. |
| Passe réussie | StatsBomb : `pass_outcome` vide. WhoScored : `Pass` + `Successful` ; `OffsidePass` = passe ratée. |
| Tir cadré | But + arrêt du gardien. Les tirs **contrés** ne sont jamais cadrés (WhoScored : `SavedShot` avec `qual_Blocked`). |
| Buts contre son camp | Pas des tirs. Lignes `own_goal_for` / `own_goal_against`. |
| xG | `xg_model` : un seul modèle (distance, angle, log(1 + distance), tête, coup franc direct), entraîné sur 3 968 tirs StatsBomb, appliqué aux 25 matchs → **à utiliser pour comparer les ères**. `xg_statsbomb` : xG officiel (17 matchs). `xg` : officiel si dispo, sinon modèle, avec `xg_source`. Penalty = 0,7835. |
| Centres | Corners exclus (StatsBomb ne les marque jamais comme centres, WhoScored oui). |
| Progressif | Passe réussie hors coups de pied arrêtés (ou conduite) qui réduit d'au moins 25 % la distance au but. |
| Entrée dernier tiers | Passe réussie, départ x < 80, arrivée x ≥ 80. |
| Entrée surface | Passe réussie arrivant dans la surface (x ≥ 102, 18 ≤ y ≤ 62) depuis l'extérieur, hors corners et touches. |
| Noms de joueurs | Un nom par joueur (surnom StatsBomb, orthographe WhoScored si le joueur est dans les deux). 14 joueurs présents dans les deux ères. |

**Modèle xG** (validation croisée 5 plis) : log-loss 0,272 (xG StatsBomb : 0,248), AUC 0,759, corrélation 0,81 avec l'xG StatsBomb. Sur les 17 matchs StatsBomb, il donne 29,2 xG contre 30,3 officiels.

## Limites à afficher dans l'appli
- **Conduites de balle** (`carry`, `carries`, `progressive_carries`) : StatsBomb seulement, vide pour la CDM 2026.
- **Actions défensives** (tacles réussis, interceptions, dégagements, récupérations) : définitions proches mais pas identiques entre fournisseurs → comparer avec prudence.
- **Pressing** : StatsBomb seulement, non inclus.
- 10 matchs contre 15, effectif et adversaires différents : écarts = tendances, pas causalité.

## Colonnes — `spain_matches.csv`
| Colonne | Description |
|---|---|
| `match_no` | Ordre chronologique 1-25 |
| `match_id` | `SB_<id>` ou `WS_<id>` |
| `source` | StatsBomb / WhoScored |
| `era` | Luis Enrique / Luis de la Fuente |
| `tournament`, `tournament_label` | EURO2020, WC2022, EURO2024, WC2026 |
| `date`, `round`, `opponent`, `venue` | Infos match |
| `goals_for`, `goals_against`, `result`, `points` | Après 120' |
| `extra_time`, `minutes` | Prolongation, 90/120 |
| `shootout`, `shootout_for`, `shootout_against` | won/lost, score des tirs au but |
| `pass_share` | Part des passes (%), anciennement `possession_pass_share` |
| `pass_completion` | % passes réussies |
| `passes`, `passes_completed`, `progressive_passes`, `passes_into_final_third`, `passes_into_box`, `key_passes`, `crosses` | Passes |
| `shots`, `shots_on_target`, `shots_blocked`, `np_shots`, `penalties`, `goals_non_og` | Tirs |
| `xg_model`, `npxg_model`, `xg_statsbomb`, `npxg_statsbomb` | xG (np = hors penalty) |
| `tackles_won`, `interceptions`, `clearances`, `ball_recoveries`, `dribbles_completed` | Défense / dribbles |
| `carries`, `progressive_carries` | StatsBomb seulement |
| `opp_*` | Mêmes métriques pour l'adversaire |

## Colonnes — `spain_events.csv`
| Colonne | Description |
|---|---|
| `source`, `match_id`, `tournament`, `era`, `date`, `opponent` | Contexte |
| `event_id` | Identifiant unique : UUID StatsBomb, ou `<match>-<équipe>-<eventId>` pour WhoScored. Le `-for` final marque la ligne `own_goal_for`, déduite du but contre son camp. |
| `period` (1-4), `minute`, `second` | Temps |
| `team`, `is_spain`, `player` | Acteur |
| `event_type` | pass, shot, carry, ball_recovery, interception, clearance, tackle, block, dribble, dribbled_past, aerial, foul, dispossessed, miscontrol, keeper, own_goal_for, own_goal_against |
| `x`, `y`, `end_x`, `end_y` | Repère 120×80 |
| `outcome_success` | Passe réussie / tacle gagné / dribble réussi |
| `is_throw_in`, `is_corner`, `is_free_kick`, `is_goal_kick`, `is_kick_off`, `is_set_piece` | Type de passe |
| `is_cross`, `is_key_pass`, `is_assist`, `is_progressive`, `into_final_third`, `into_box` | Flags passes |
| `shot_outcome` | goal, saved, blocked, off_target, post |
| `is_penalty`, `is_header`, `is_direct_free_kick` | Flags tirs |
| `xg_statsbomb`, `xg_model`, `xg`, `xg_source` | xG |

## Reconstruire
```bash
pip install -r requirements-dev.txt
python scripts/fetch_data.py
python scripts/build_dataset.py
python scripts/validate.py Data/processed
```
Les sources sont figées sur un commit précis de chaque dépôt. Les événements simultanés gardent l'ordre du fournisseur.

Crédits : StatsBomb Open Data ; WhoScored (données CDM 2026), collecte Noah Bair (nlbair/wc2026-events).
