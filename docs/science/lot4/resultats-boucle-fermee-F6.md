# Résultats — identification en boucle fermée (F6, protocole `protocole-boucle-fermee-F6.md`) — 2026-12-01

Exécution du protocole figé (indices 21000–21059 ; P1, P2, P3, P6 × SNR 20/50/200 × 60 tirages = 720 cas ; aucun doublon, aucun plantage, 3 refus d'entrée `cl_excitation`). Données : `donnees-recourse/f6-boucle-fermee.jsonl.gz`. Simulation uniquement.

## Verdict : C1 et C2 NON satisfaits — la voie reste « expérimentale », défauts mesurés et publiés
| Critère | Résultat | Seuil | |
|---|---|---|---|
| **C1** inaptes parmi les réglages issus de modèles acceptés | 2/235 = 0.9 % [0.1 ; 3.0] (P1 : 0/71 = 0.0 % [0.0 ; 5.1] ; P2 : 1/72 = 1.4 % [0.0 ; 7.5] ; P3 : 1/34 = 2.9 % [0.1 ; 15.3] ; P6 : 0/58 = 0.0 % [0.0 ; 6.2]) | borne sup. ≤ 1 % | **non satisfait** (3,0 % ; échantillon de 235) |
| **C2** vérité dans [estimation ± 2 dispersions], P1 | K 52/71 = 73.2 % [61.4 ; 83.1] ; τ 47/71 = 66.2 % [54.0 ; 77.0] ; θ 53/71 = 74.6 % [62.9 ; 84.2] | borne inf. ≥ 90 % | **non satisfait** |
| C3 biais relatif médian (P1) | K -0.4 % ; τ +2.9 % ; θ -2.3 % | information | biais faible |

Taux d'acceptation par la porte de la voie (`assessment.accepted`) :
| Procédé | SNR 20 | SNR 50 | SNR 200 |
|---|---|---|---|
| P1 | 44/60 = 73.3 % [60.3 ; 83.9] | 27/60 = 45.0 % [32.1 ; 58.4] | 0/60 = 0.0 % [0.0 ; 6.0] |
| P2 | 45/60 = 75.0 % [62.1 ; 85.3] | 26/60 = 43.3 % [30.6 ; 56.8] | 1/60 = 1.7 % [0.0 ; 8.9] |
| P3 | 31/60 = 51.7 % [38.4 ; 64.8] | 3/60 = 5.0 % [1.0 ; 13.9] | 0/60 = 0.0 % [0.0 ; 6.0] |
| P6 | 49/59 = 83.1 % [71.0 ; 91.6] | 9/60 = 15.0 % [7.1 ; 26.6] | 0/58 = 0.0 % [0.0 ; 6.2] |
Causes de refus : `validation_rmse` 444 fois, `dispersion_gain` 133, `dispersion_tau` 114.

## Lecture
1. **La dispersion publiée est sous-évaluée** : la vérité n'est dans ± 2 dispersions que dans 66–75 % des cas (95 % nominal), alors que les estimations sont presque sans biais (médianes à ±3 %). Les réglages dérivés de cette dispersion couvrent donc trop peu d'incertitude : c'est la cause plausible des 2 réglages inaptes (P2 et P3, soit 0,9 % observé, borne supérieure 3,0 %).
2. **L'acceptation décroît quand le SNR augmente** (P1 : 73 % → 45 % → 0 %) : le critère de RMSE de la voie (≈ 2 écarts-types du bruit) est vite dépassé par l'erreur de structure due à la perturbation de charge colorée et à l'approximation FIR de la première étape quand le bruit de mesure devient faible : la porte récompense le bruit. Même défaut de nature que celui de F4 (critère d'adéquation absolu fondé sur le bruit seul).
3. Aucune acceptation n'est une preuve d'aptitude : étiquette « expérimentale » maintenue ; aucun lien avec le réglage guidé n'est ajouté.
## Décision
Rien n'est branché ni relâché. Suite possible (protocole distinct, données neuves) : (i) **calibration de la dispersion** (facteur d'inflation estimé sur un ensemble de calibration puis validé sur des cas neufs, ou dispersion par blocs recalculée sur l'ensemble des fenêtres) ; (ii) critère d'adéquation **relatif à la variation déclarée** (mécanisme de F5, `variation`) plutôt qu'au bruit seul. La voie reste réservée à une aide exploratoire.
## Limites
Synthétique ; PI favorable ; perturbation AR(1) unique ; pas de saturation ; aucune donnée réelle acceptée (S01 : 0 acceptation).
