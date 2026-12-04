# Résultats F26 — origine des abstentions de la porte en bruit coloré — 2026-12-04

Protocole : `protocole-abstentions-bruit-colore-F26.md` (+ addendum 1), pré-enregistré avant le banc (commits d3c7637, b198b46 ; banc 1599f32). Critères descriptifs figés, non modifiés. Synthétique, non qualifié industriellement.

## Exécution et intégrité
Run GitHub Actions 47431418437, code épinglé 1599f32, arbre `engine` 1578500e (inchangé), 16 lots. Artefact `camp-f26-1599f32b-final-run47431418437` (id 15894995902), SHA-256 `a3e5d156…0d2c18` identique au condensat GitHub. `verify` : 1 200/1 200 cas distincts, 0 manquant, 0 doublon, 0 plantage, 16 provenances compatibles, politiques adoptées partout. Contrôle de graine : 0 cas (pas de graine locale : il ne démontre rien). Reproductibilité : 10 cas tirés au hasard (graine 2612) recalculés, **0 écart**. 134 cas non analysables (erreur d'identification ou d'orientation) : publiés, hors critères.

## Résultats (1 066 cas analysables, même plante en blanc et en AR(1) 0,9)
| Critère | Résultat |
|---|---|
| **A1** abstentions, blanc | 48/1 066 = 4,5 % [3,3 ; 5,9 %] |
| **A1** abstentions, AR(1) 0,9 | **864/1 066 = 81,0 % [78,6 ; 83,4 %]** ; 819 abstenus en AR(1) seulement, 3 en blanc seulement |
| **A2** abstentions AR(1) dont le rejet comprend `validation_residuals` | **860/864 (99,5 %)** ; `validation_rmse` 712 (82 %) ; les deux 709 ; ni l'un ni l'autre 1 |
| A2 famille acceptée si on retirait le motif | sans `validation_residuals` : 459/864 (53 %) ; sans `validation_rmse` : 60/864 (7 %) |
| A2 autres motifs (occurrences) | `parameter_bound` 1 424, `short_horizon` 1 195 (FOPDT), queue d'intégrateur 125 |
| **A3** autocorrélation retard 1 des résidus / seuil, cas abstenus en AR(1) seulement | médiane 5,6 (P10–P90 3,6–7,4) |
| **A4** inaptes parmi les recommandations émises en AR(1) | P0 0/176 [0 ; 2,07 %] ; P1 robustes 0/167 [0 ; 2,18 %] |

Abstention AR(1) par strate : I1 425/536, I2 439/530 ; SNR 20 : 267/333, 50 : 306/368, 200 : 291/365 ; L 2 : 198/268, 3 : 215/268, 5 : 221/268, 8 : 230/266. Aucune strate n'est épargnée.

## Lecture (limites incluses)
1. **La cause est la corrélation des résidus** : `validation_residuals` figure dans 99,5 % des abstentions AR(1) ; la règle préalable du protocole (> 50 %) est atteinte. `validation_rmse` y contribue aussi (82 %), mais ne suffit pas seul à expliquer (7 %).
2. Le coût en couverture est massif et uniforme : 4,5 % → 81 % d'abstentions, quel que soit SNR, L ou famille.
3. **Sécurité inchangée** : 0 inapte parmi les recommandations émises ; mais l'effectif (176/167) est inférieur à 367 : **la borne ≤ 1 % n'est pas démontrée par F26** (F25 la démontre par ailleurs pour D1 en AR(1)).
4. Le seuil de corrélation des résidus (retard 1) dépassé d'un facteur 5,6 est cohérent avec une corrélation de bruit ≈ 0,9 : la porte à profil de bruit (W9b) compare les résidus au bruit mesuré, mais ne les accepte pas ici. **Mécanisme exact non démontré** (hypothèse non testée : composante basse fréquence de l'erreur d'estimation additionnée au bruit AR(1), poussant l'autocorrélation au-delà de celle du bruit, test de Fisher à 99 % sur ≈ 270 points).
5. Ces abstentions sont « données insuffisantes / porte non satisfaite », pas une incompatibilité démontrée du modèle.

## Décision
Selon la règle préalable : `validation_residuals` domine ⇒ **nouveau protocole** (F27, indices neufs ≥ 89000) pour une correction **justifiée par une référence** (autocorrélation des résidus sous bruit AR(1), degrés de liberté effectifs, Bartlett 1946, Box–Jenkins), évaluée sur couverture **et** sécurité (borne ≤ 1 %, n ≥ 367). **Aucun seuil n'est assoupli** pour gagner de la couverture ; si la sécurité n'est pas démontrée, la correction est rejetée et publiée.

Données : `donnees-recourse/f26.jsonl.gz` ; chiffres : `resultats-abstentions-bruit-colore-F26.json`.
