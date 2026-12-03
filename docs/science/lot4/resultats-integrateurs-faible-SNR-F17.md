# Résultats — instruction du résidu d'inaptes des intégrateurs à faible SNR (F17) — 2026-12-03

Protocole : `protocole-integrateurs-faible-SNR-F17.md` (commit 06784a7, avant code). Banc `run_f17.py` (commit suivant, avant exécution), analyseur `analyze_f17.py`. 3 200 cas (I1/I2 × SNR 20/50 × L 2/3/5/8, indices 80000–80199), 0 plantage, 0 doublon, politiques adoptées enregistrées sur chaque ligne. Données `donnees-recourse/f17.jsonl.gz`, chiffres `resultats-integrateurs-faible-SNR-F17.json`.

## Résultats (défavorables, publiés)
| Critère | Résultat |
|---|---|
| **Q1** inaptes (Ms vrai > 2,0) parmi les réglages d'intégrateurs | **29/2 574 = 1,13 % [0,76 ; 1,61]** → **NON satisfait** (borne 1,61 % > 1 %) |
| Strate SNR 20 / 50 | 25/1 330 (1,88 %) / 4/1 244 (0,32 % [0,09 ; 0,82]) |
| Strate longueur 2 / 3 / 5 / 8 | 18/607 (2,97 %) / 8/628 (1,27 %) / 0/652 / 3/687 |
| Famille I1 / I2 | 3/1 405 (0,21 % [0,04 ; 0,62]) / **26/1 169 (2,22 % [1,46 ; 3,24])** |
| Pire cellule | I2, L2, SNR 20 : 16/144 ; I2, L3, SNR 20 : 7/166 |
| **Q2** inaptes hors boîte (H1) / dans la boîte (H2) | **29 / 0** → H1 dominante (sous-couverture de la boîte), H2 non observée |
| Couverture de la boîte sur tous les réglages (vrai gain ∈ boîte ; vrai retard ∈ boîte ; conjointe) | 73,9 % ; 82,9 % ; **69,5 %** (nominal visé ≈ 95 % ; retard de référence I2 = θ + t0) |
| Inaptes : rapport estimation/vrai (médianes) | gain 0,64 ; retard 0,43 : pente et retard **sous-estimés** |
| **Q3** cumul F16 + F17, SNR ≤ 50 | 34/3 218 = 1,06 % [0,73 ; 1,47] |

Tous les inaptes ont Ms entre 2,01 et 3,01, **aucun n'est instable**.

## Analyse exploratoire post hoc (non pré-enregistrée ; étiquetée comme telle)
Sur les 1 169 réglages d'intégrateurs I2, les inaptes se concentrent là où la constante de temps de l'I2 est comparable à la durée de l'essai : t0/T < 0,3 : 1 inapte/1 088 ; 0,3 ≤ t0/T < 0,5 : 7/60 ; t0/T ≥ 0,5 : 18/21. Dans ce régime la réponse n'a pas encore atteint sa rampe asymptotique : un intégrateur pur est un modèle mal spécifié (le test de queue R3 « aucun ralentissement démontré » l'admet faute de preuve du contraire : **absence de preuve ≠ preuve d'absence**, CLAUDE.md §3) ; la boîte d'incertitude, qui mesure la variance d'estimation et non l'erreur de spécification, ne couvre pas le procédé.

## Lecture et limite de cette étude
- **Q1 non satisfait** : le risque résiduel de la chaîne F1 sur les intégrateurs à faible SNR n'est **pas** ≤ 1 %, et il est plus élevé que l'estimation de F16 (0,45 %, qui portait sur tous SNR).
- **Portée** : le banc F1 (`run_families`) retient l'orientation « v2 » dont l'ensemble plausible est {Intégrateur, FOPDT}. La production (orientation v3 adoptée en F3) ajoute `IntegrateurInertie` (IPDT) à cet ensemble (`trial_orientation._families`) : la famille correctement spécifiée pour I2 y est candidate. **Ce résultat décrit donc la chaîne du banc F1, pas encore la chaîne de production**. Cela est traité par le protocole F18 (chaîne de production, mêmes cellules, indices neufs). Aucune modification du moteur n'est décidée ici.
- Aucun seuil, aucune limite d'objectif, aucun critère modifié.
