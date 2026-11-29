# Amendement au diagnostic automatique — v1.2 (2026-11-29, écrit AVANT l'implémentation et AVANT toute évaluation)

## Origine
Instruction du client (2026-11-28) : « ne considère pas systématiquement qu'un plateau initial est une condition normale. Une saturation peut préexister au début de l'acquisition. Distingue les conditions initiales normales, les saturations confirmées et les situations indéterminées, sans supprimer arbitrairement des données utiles. »
Constat de départ (v1.1.0) : un séjour à une limite qui commence au début de la fenêtre (ligne de base à 0 %) est compté comme saturation (faux positif possible sur un essai conçu) ; l'inverse (le déclarer « normal » par défaut) serait faux aussi, car l'actionneur peut être saturé depuis avant l'acquisition.

## Règle v1.2.0 (paramètres a priori, jamais ajustés sur les données)
Chaque séjour d'au moins MIN_RUN = 3 échantillons à une limite connue (règle v1.1.0 inchangée pour la détection) reçoit **un état** fondé sur la preuve disponible :
1. **`confirmed`** (saturation confirmée) : le séjour est **atteint depuis l'intérieur de la plage** — l'échantillon valide immédiatement précédent est strictement entre les deux limites.
2. **`normal_initial`** (condition initiale normale) : le séjour **commence au premier échantillon de la fenêtre** ET l'appelant a **déclaré** que la ligne de base est une condition initiale normale (champ facultatif `initialCondition: "normal"`, p. ex. essai conçu depuis une ligne de base connue) ET il ne couvre pas toute la fenêtre. Sans déclaration, ce cas n'est **jamais** supposé normal.
3. **`indeterminate`** (situation indéterminée) : tout autre cas — séjour initial non déclaré, séjour couvrant toute la fenêtre, séjour précédé d'un échantillon manquant ou invalide. Le diagnostic le dit et demande une confirmation (action : vérifier le mode manuel/auto et l'historique avant la fenêtre, ou déclarer la condition initiale).
Aucune donnée n'est supprimée ni exclue automatiquement : le diagnostic ne fait que **qualifier** (la décision d'exclure une fenêtre reste à l'identification/à l'utilisateur, avec explication). `fraction` (part totale à une limite) reste **identique à la v1.1.0** ; s'ajoutent `runs` [{start,end,side,status}] et `fractionByStatus` {confirmed, normalInitial, indeterminate}. Contrat IPC révision 7 (additif).

## Limites assumées
Sans mode manuel/auto ni consigne, un séjour initial reste indéterminé : l'outil ne devine pas. Une saturation confirmée n'est pas nécessairement « mauvaise » (essai volontaire jusqu'à la limite) ; elle est signalée, pas jugée.

## Vérification pré-enregistrée (critères fixés ici)
(a) **Non-régression S01 B et C** : pertes de capteur détectées 100 % (inchangé) ; pour chaque fichier, `fraction` v1.2.0 == `fraction` v1.1.0 (rien n'est perdu) et somme des trois parts d'état == `fraction`. La répartition par état est **rapportée sans seuil**.
(b) **Échelon depuis une ligne de base à la limite** (0 → 30 → 0 puis 100 → 70 → 100, unité %) : 0 `confirmed` ; séjours initiaux `indeterminate` sans déclaration ; `normal_initial` avec `initialCondition: "normal"` ; 0 `indeterminate` dans ce dernier cas pour le séjour initial.
(c) **Montée réelle depuis l'intérieur** (40 → 100 puis maintien) : exactement 1 `confirmed`, 0 `indeterminate`.
(d) **Aucune fausse alerte** sur échelon 40-50-40, séquence pseudo-aléatoire 20/60, S03 (non évaluable), S04 : 0 séjour.
(e) **Fenêtre entière à la limite** : `indeterminate` même avec la déclaration ; **échantillon manquant juste avant le séjour** : `indeterminate`.
Toute violation de (a)–(e) retire l'amendement et publie le motif.

## Résultat de la vérification (exécutée après l'implémentation ; critères inchangés)
Script : `tests/reference/real_data/diagnosis_v12_check.py` ; moteur `signal_diagnosis 1.2.0`, contrat révision 7 ; données originales inchangées (S01 Dataset_v2.zip B+C, 19 fichiers ; S03 ; S04).
```
(a) S01 B+C : pertes de capteur 9812 / 9812 manquées 0 | fraction v1.2 == v1.1 et partition exacte : True | fichiers 19
    répartition moyenne par état (rapportée, sans seuil) : confirmed 0.2132, normalInitial 0.0, indeterminate 0.0045
(b) base 0 / 100 : sans déclaration ['indeterminate'] | déclaré normal ['normal_initial']
(c) montée depuis l'intérieur : ['confirmed']
(d) échelon 40-50-40, PRBS 20/60, S03 (non évaluable), S04 : 0 séjour
(e) fenêtre entière déclarée normale : ['indeterminate'] | échantillon manquant avant : ['indeterminate']
VERDICT : critères (a)-(e) satisfaits
```
**Lecture** : sur S01 B/C, 21,3 % du temps de commande est en saturation confirmée (atteinte depuis l'intérieur de la plage) et 0,45 % est indéterminé (séjours commençant au début du fichier) ; aucun n'est supposé normal. Amendement **adopté**. **Limites** : sur une fenêtre extraite d'un enregistrement (`rowStart` > 0), le « début de fenêtre » est celui de la fenêtre, pas du fichier : un séjour qui y commence reste `indeterminate` (choix prudent). Pas de preuve par mode manuel/auto ni par erreur de suivi de consigne à ce stade ; un seul banc réel (S01) pour la saturation confirmée. L'affichage C# (état par séjour, explication, action) reste à faire.
