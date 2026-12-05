# Résultats F29 — non-régression de F23 (SOPDT) et F25 (intégrateurs AR(1)) sous `validation_gate` 1.2.0 — 2026-12-05

Protocole : `protocole-non-regression-porte-bartlett-F29.md`, pré-enregistré avant les bancs (a34fe0e). Critères figés (ceux de F23 et de F25), évalués par leurs analyseurs inchangés. Rejeu à l'identique (mêmes indices), seul le moteur change. Synthétique, non qualifié industriellement.

## Exécution et intégrité
Run 47566783373, code épinglé ea050fe, arbre `engine` ec3ec36e, 16 lots par campagne. Artefacts `camp-f29a-ea050fe7-final-…` (id 15954166042) et `camp-f29b-ea050fe7-final-…` (id 15953364240), SHA-256 identiques aux condensats GitHub. `verify` : F29a 5 994/5 994, F29b 4 800/4 800 ; 0 manquant, 0 doublon, 0 plantage, 16 provenances chacun, politique `bartlett` dans 100 % des lignes. Contrôle de graine : 0 cas (pas de graine locale). Reproductibilité : 10 cas par campagne recalculés (graine 2913), **0 écart**.

## Résultats
| Critère | Rejeu 1.2.0 | Original (1.1.0) | Verdict |
|---|---|---|---|
| **F29a S1** SOPDT robustes inaptes | **1/1 090 [0,002 ; 0,51 %]** | 1/1 092 [0,002 ; 0,51 %] | **satisfait** |
| **F29a S2** toutes familles robustes | **1/3 563 [0,001 ; 0,16 %]** | 1/3 558 | **satisfait** |
| **F29a S3** P1 inapte et P0 non | aucun cas | aucun | **satisfait** |
| **F29b R1** inaptes parmi les robustes P1 | **0/1 328 [0 ; 0,28 %]** | 0/775 [0 ; 0,475 %] | **satisfait** |
| **F29b R2** | aucun cas | aucun | **satisfait** |

Informations : l'unique inapte de F23 (P6/L3/SNR20/85001, Ms 2,22) reste l'unique inapte. **F29a** : 9 cas sur 5 535 changent d'issue (5 abstentions → recommandation, 4 changements de structure), aucun inapte parmi eux, aucune recommandation perdue. **F29b** : 689 cas sur 4 677 changent d'issue (569 abstentions → recommandation, 24 réglages refusés → recommandés, 85 abstentions → réglage refusé, 11 recommandations modifiées), **aucune recommandation perdue, aucun cas modifié inapte** ; recommandations P0 : 840 → 1 433 (+70 %), robustes P1 : 775 → 1 328, refus P1 : 151 → 246 ; référence P0 seule : 8/840 → 11/1 433 inaptes (0,77 %).

## Limites (publiées)
1. Sur F29b les recommandations P0 seules restent à 11/1 433 inaptes : la sécurité repose sur la chaîne P1 (robustesse estimée), pas sur la porte seule.
2. La couverture en AR(1) reste faible (≈ 30 %) ; les autres motifs de rejet restent à instruire.
3. Mêmes plantes, mêmes indices que les originaux, synthétiques ; F1/F2/F4–F7 et autres campagnes FOPDT non rejouées ; ≠ qualification industrielle.

## Décision (règle préalable)
Tous les critères satisfaits ⇒ les décisions de F23 (sécurité SOPDT) et de F25 (D1 en AR(1) 0,9) sont **confirmées sous 1.2.0** ; le défaut `bartlett` est conservé.

Données : `donnees-recourse/f29a.jsonl.gz`, `f29b.jsonl.gz` ; chiffres : `resultats-non-regression-porte-bartlett-F29a-F23.json`, `-F29b-F25.json`.
