# Résultats — boucle fermée, test de reproductibilité des deux fenêtres (F7, protocole `protocole-boucle-fermee-F7.md`) — 2026-12-01

Exécution du protocole figé (indices 23000–23149 ; **1 800 cas calculés**, aucun doublon, aucun plantage ; deux cas (P3 / SNR 20 et 50 / tirage 23116) ne se terminaient pas dans un premier temps : cause trouvée **dans le moteur** (voir ci-dessous), corrigée, puis ces cas ont été calculés et ajoutés — le verdict est identique avec ou sans eux). Données : `donnees-recourse/f7-boucle-fermee.jsonl.gz`.

## Verdict : la règle G n'est PAS adoptée — elle aggrave les trois indicateurs
| Critère | Résultat | Seuil | |
|---|---|---|---|
| **G1** calibration P1 (modèles acceptés par G) | gain 19/49 = 38.8 % [25.2 ; 53.8] ; tau 18/49 = 36.7 % [23.4 ; 51.7] ; delay 30/49 = 61.2 % [46.2 ; 74.8] | borne inf. ≥ 90 % | **non satisfait** |
| **G2** inaptes parmi les réglages issus de modèles acceptés par G | 7/168 = 4.2 % [1.7 ; 8.4] | borne sup. ≤ 1 % | **non satisfait** |
| **G3** taux d'acceptation de G | 168/1792 = 9.4 % [8.1 ; 10.8] (SNR 20 / 50 / 200 : 20.1 / 7.9 / 0.2 %) | ≥ 10 % | **non satisfait** |
Référence (voie actuelle A) : acceptation 557/1792 = 31.1 % [28.9 ; 33.3] ; calibration P1 : gain 114/179 = 63.7 % [56.2 ; 70.7] ; tau 114/179 = 63.7 % [56.2 ; 70.7] ; delay 132/179 = 73.7 % [66.7 ; 80.0] ; inaptes 8/556 = 1.4 % [0.6 ; 2.8] (P1 : 2/178 = 1.1 % [0.1 ; 4.0] ; P2 : 2/167 = 1.2 % [0.1 ; 4.3] ; P3 : 2/90 = 2.2 % [0.3 ; 7.8] ; P6 : 2/121 = 1.7 % [0.2 ; 5.8]).

## Lecture
1. **Le test de reproductibilité sélectionne les mauvais cas** : parmi les modèles qui passent, la couverture de la vérité tombe de 64–74 % (A) à 37–61 % (G) et les inaptes montent de 1.4 % à 4.2 %. Un écart faible entre les deux fenêtres **n'implique pas** une estimation proche de la vérité : les deux fenêtres partagent la même **erreur systématique** (approximation FIR de la première étape, perturbation de charge colorée, structure du procédé) ; leur concordance mesure la répétabilité, pas l'exactitude.
2. **L'acceptation s'effondre** (31 % → 9 %, 0,2 % à SNR 200) : la règle rend la voie quasi inutilisable.
3. **Confirmation de F6 sur des données neuves** : la voie actuelle A a, sur 555 réglages, 1,4 % d'inaptes (borne supérieure 2,8 %) et une dispersion sous-évaluée (calibration 64–74 %).
## Décision
Aucune modification. La voie reste « expérimentale » et réservée à une aide exploratoire. **L'approche suivante n'est pas un durcissement de la porte actuelle mais une autre méthode d'estimation** (erreur de prédiction avec modèle de bruit, ou variable instrumentale ; Ljung 1999 ; Söderström & Stoica 1989 ; Forssell & Ljung 1999) : nouveau développement hors du périmètre qu'un réglage de seuils peut couvrir, à engager par protocole distinct.
## Limites
Celles de F6.
## Défaut du moteur découvert par les cas non terminés (corrigé)
`stability_margins.analyze` (marges de stabilité du réglage guidé) énumérait les croisements de phase par une boucle sur l'indice k : avec un coin d'incertitude de constante de temps de 0,1 s et un retard de 280 s (rapport admis jusqu'à 1e8), il y en avait 4,5·10⁵ et le calcul durait **plusieurs minutes** (dans l'application : dépassement du délai du moteur). Correction : énumération vectorisée par intervalle de grille, affinage des 40 croisements de plus grand module (le gain minimal est celui du plus grand module) ; équivalence exacte avec l'ancienne implémentation sur 400 boucles aléatoires, cas pathologique : 0,11 s ; tests de régression `test_margins_pathological.py`.
