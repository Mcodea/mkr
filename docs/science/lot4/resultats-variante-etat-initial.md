# Variante « état initial estimé » (Ljung 1999) — résultats et adoption (`arx 1.3.0`)

> **RETRAIT (2026-11-28, voir `resultats-arx-1.3.x-retrait.md`)** : cette adoption a été **annulée**. La CI a révélé une exception et une régression de performance de la 1.3.0 non mesurées ici ; la correction 1.3.2 a échoué au critère (a) sur graines neuves. `arx 1.1.1` est en service. Les résultats ci-dessous restent valides pour ce qu'ils mesurent (graines 5000–5199, séquences pseudo-aléatoires), mais ne suffisaient pas à justifier l'adoption.

Pré-enregistrement : addendum 3 de `protocole-critere-arx-automatique.md` (commit antérieur à l'exécution ; décision du client du 2026-11-28 : critères et tests inchangés). Étude : `tests/reference/real_data/arx_initial_state_study.py`, données `resultats-variante-etat-initial.json`. Graines **neuves** 5000–5199, 200 cas par cellule, populations synthétiques à vérité de structure connue. Comparaison `arx 1.1.0` (amorçage sur échantillons mesurés) / variante (état initial estimé avec les paramètres, coût sur toute la série ; tests de résidus de la 1.1.0 inchangés).

## Résultats (limite fixe de 10 % de l'étendue)
| Population | σ | arx 1.1.0 | variante |
|---|---|---|---|
| P1 FOPDT (adéquat) | 0,01 / 0,04 / 0,10 | 95,0 / 99,0 / 98,0 % | 96,5 / 99,0 / 98,0 % |
| P2 SOPDT (adéquat) | 0,01 | 76,0 % | **87,0 %** |
| | 0,04 | 87,5 % | **97,5 %** |
| | 0,10 | 87,5 % | **96,0 %** |
| P3 Hammerstein (inadéquat) | 0,01 / 0,04 / 0,10 | 27,0 / 56,0 / 32,5 % | identique |
| P4 gain non invariant (inadéquat) | 0,01 / 0,04 / 0,10 | 0,0 / 0,0 / 0,0 % | identique |
S03 refusé aux quatre niveaux dans les deux versions. Règle automatique 3 σ̂ (non adoptée) : mêmes tendances (P2 75,0 → 86,0 % à σ = 0,01).

## Critères d'adoption fixés d'avance
(a) puissance : **satisfait** · (b) faux positifs de structure : **satisfait** (variation nulle) · (c) S03 refusé : **satisfait** · (d) **529 tests du moteur passent sans modification, 0 échec, 0 erreur (4 ignorés comme avant)**, y compris `test_true_first_order_is_still_published…` qui bloquait le candidat 1.2.0 · (e) informatif.

## Décision
**Adoptée : `arx 1.3.0`** (commit distinct modifiant `engine/arx.py`). La fonction de la 1.1.0 est conservée sous le nom `output_error_fit_seeded` pour la reproductibilité des études. La numérotation saute la 1.2.0, candidat **non** adopté (`candidat-arx-1.2.0.patch`).
**Limites** : synthétique, bruit blanc gaussien, un seul échantillonnage, la vérité est la structure (pas l'aptitude à la régulation) ; la limite d'erreur saisie par l'utilisateur subsiste (F-ARX-1) ; l'abstention restante (3–13 % des SOPDT adéquats) n'est pas étudiée ; la variante ajoute des paramètres de nuisance (coût de calcul mesuré équivalent : 0,79 contre 0,71 s pour 10 cas) ; aucune donnée réelle supplémentaire (S03 reste refusé comme avant).
