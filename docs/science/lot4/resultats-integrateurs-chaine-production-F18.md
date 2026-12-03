# Résultats — intégrateurs à faible SNR sur la chaîne de production (F18) — 2026-12-03

Protocole : `protocole-integrateurs-chaine-production-F18.md` (commit avant code). Banc `run_f18.py` (chaîne de `run_factorial3.run_case`, politiques adoptées enregistrées), analyseur `analyze_f18.py`. 3 200 cas (I1/I2 × SNR 20/50 × L 2/3/5/8, bruit blanc, indices 81000–81199), 0 plantage, 0 doublon ; 360 cas sans analyse possible (erreur d'identification antérieure à toute famille) ; 2 840 analysables. Données `donnees-recourse/f18.jsonl.gz`, chiffres `resultats-integrateurs-chaine-production-F18.json`.

## Résultats (défavorables, publiés)
| Critère | Résultat |
|---|---|
| **R1** inaptes (Ms vrai > 2,0) parmi les réglages d'intégrateur de l'arm V (orientation v3 + comparaison) | **47/2 715 = 1,73 % [1,27 ; 2,30]** → **NON satisfait** |
| Composition | 2 579 `Integrateur` (47 inaptes), 136 `IntegrateurInertie` (**0 inapte**) ; 100 % des recommandations à incertitude quantifiée |
| Par famille vraie | I1 : 2/1 421 ; **I2 : 45/1 294** |
| Par longueur | L2 : 33/645 ; L3 : 13/658 ; L5 : 0/692 ; L8 : 1/720 |
| Par SNR | SNR 20 : 35/1 349 ; SNR 50 : 12/1 366 |
| **R2** toutes recommandations de V | 47/2 715 (identique : toute recommandation est intégrante) |
| **R3** non-régression appariée (V inapte, A1 non inapte) | **26 cas : critère NON satisfait** à la lettre (voir lecture) |
| R4 (information) | V recommande 2 715/2 840 (A1 : 2 455) ; refus de réglage 15 ; abstentions 110 |

## Lecture
- **R1 non satisfait, plus défavorable que F17** (1,73 % contre 1,13 %) : la chaîne de production (v3, IPDT candidate) ne corrige pas le résidu ; les 47 inaptes sont tous des sélections `Integrateur`, jamais `IntegrateurInertie` (0/136) : sur essai court la comparaison retient l'intégrateur pur par parcimonie (« lowest_parameter_count », sans amélioration significative démontrée de l'IPDT) alors que, d'après F17, le procédé n'est pas dans sa boîte d'incertitude.
- **R3** : les 26 cas sont tous des cas où l'arm A1 s'abstient (A1 applique la porte sans profil de bruit : critère plus sévère que la comparaison de production, qui utilise le bruit mesuré de W9b) ; sur les 2 455 cas où A1 et V recommandent tous deux un intégrateur, **les réglages sont identiques** (21 inaptes communs). R3 est néanmoins publié comme non satisfait, sans réinterprétation du critère : l'arm V recommande plus de cas, et ces cas supplémentaires comportent 26 inaptes.
- **Limite de ce banc** : la chaîne `run_factorial3` règle avec les erreurs-types de profil seules. L'application applique en plus, pour les familles compatibles, la **variation estimée** par `fitness` (E3, F12, adoptée : variation = max(erreur de validation, variation inter-essais)), qui élargit la boîte quand le modèle est mal spécifié. Ce banc **n'inclut pas E3** : sa chaîne n'est donc pas encore la production complète pour le réglage. L'effet de E3 sur ce résidu n'est pas mesuré : c'est l'objet du protocole F19.
- Aucun seuil, aucune limite, aucun critère modifié ; aucune modification du moteur.
