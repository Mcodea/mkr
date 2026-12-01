# Résultats — boucle fermée, test de reproductibilité des deux fenêtres (F7, protocole `protocole-boucle-fermee-F7.md`) — 2026-12-01

Exécution du protocole figé (indices 23000–23149 ; 1 800 cas prévus : **1 798 calculés, 2 non terminés** — P3 / SNR 20 et 50 / tirage 23116 : le calcul dépasse 120 s sans aboutir (cause non analysée : défaut de terminaison du générateur ou de l'ajustement), publiés comme **non terminés**, non comptés ; aucun doublon, aucun plantage). Données : `donnees-recourse/f7-boucle-fermee.jsonl.gz`.

## Verdict : la règle G n'est PAS adoptée — elle aggrave les trois indicateurs
| Critère | Résultat | Seuil | |
|---|---|---|---|
| **G1** calibration P1 (modèles acceptés par G) | gain 19/49 = 38.8 % [25.2 ; 53.8] ; tau 18/49 = 36.7 % [23.4 ; 51.7] ; delay 30/49 = 61.2 % [46.2 ; 74.8] | borne inf. ≥ 90 % | **non satisfait** |
| **G2** inaptes parmi les réglages issus de modèles acceptés par G | 7/168 = 4.2 % [1.7 ; 8.4] | borne sup. ≤ 1 % | **non satisfait** |
| **G3** taux d'acceptation de G | 168/1790 = 9.4 % [8.1 ; 10.8] (SNR 20 / 50 / 200 : 20.2 / 7.9 / 0.2 %) | ≥ 10 % | **non satisfait** |
Référence (voie actuelle A) : acceptation 556/1790 = 31.1 % [28.9 ; 33.3] ; calibration P1 : gain 114/179 = 63.7 % [56.2 ; 70.7] ; tau 114/179 = 63.7 % [56.2 ; 70.7] ; delay 132/179 = 73.7 % [66.7 ; 80.0] ; inaptes 8/555 = 1.4 % [0.6 ; 2.8] (P1 : 2/178 = 1.1 % [0.1 ; 4.0] ; P2 : 2/167 = 1.2 % [0.1 ; 4.3] ; P3 : 2/89 = 2.2 % [0.3 ; 7.9] ; P6 : 2/121 = 1.7 % [0.2 ; 5.8]).

## Lecture
1. **Le test de reproductibilité sélectionne les mauvais cas** : parmi les modèles qui passent, la couverture de la vérité tombe de 64–74 % (A) à 37–61 % (G) et les inaptes montent de 1.4 % à 4.2 %. Un écart faible entre les deux fenêtres **n'implique pas** une estimation proche de la vérité : les deux fenêtres partagent la même **erreur systématique** (approximation FIR de la première étape, perturbation de charge colorée, structure du procédé) ; leur concordance mesure la répétabilité, pas l'exactitude.
2. **L'acceptation s'effondre** (31 % → 9 %, 0,2 % à SNR 200) : la règle rend la voie quasi inutilisable.
3. **Confirmation de F6 sur des données neuves** : la voie actuelle A a, sur 555 réglages, 1,4 % d'inaptes (borne supérieure 2,8 %) et une dispersion sous-évaluée (calibration 64–74 %).
## Décision
Aucune modification. La voie reste « expérimentale » et réservée à une aide exploratoire. **L'approche suivante n'est pas un durcissement de la porte actuelle mais une autre méthode d'estimation** (erreur de prédiction avec modèle de bruit, ou variable instrumentale ; Ljung 1999 ; Söderström & Stoica 1989 ; Forssell & Ljung 1999) : nouveau développement hors du périmètre qu'un réglage de seuils peut couvrir, à engager par protocole distinct.
## Limites
Celles de F6 ; 2 cas non terminés.
