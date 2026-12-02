# Protocole pré-enregistré — limites de l'évaluation de robustesse aux coins du domaine d'incertitude (F14) — v1.0, 2026-12-02, AVANT le code et l'exécution

## Motif
`recommend.calculate` juge un réglage sur le modèle nominal et les coins de la boîte (gain, τ1, [τ2], retard) : 9 plantes (17 avec F13). Ce choix suppose que le pic de sensibilité Ms est maximal à un sommet de la boîte. Cette hypothèse n'est **pas démontrée** : Ms n'est pas monotone en chaque paramètre (par exemple, la constante de temps intervient dans l'annulation pôle–zéro du PI et dans le terme dérivé du PID) ; la théorie de la robustesse (Morari & Zafiriou 1989 ; Skogestad & Postlethwaite 2005, §7) évalue l'ensemble d'incertitude, pas ses seuls sommets. Une évaluation aux coins peut donc **sous-estimer** le pire cas intérieur.

## Plan (déterministe, sans bruit ni identification : isole l'hypothèse « coins »)
Grille de plantes nominales **figée ici** :
- τ2/τ1 ∈ {0 (FOPDT), 0,1, 0,3, 0,6} ; θ/τ1 ∈ {0,05, 0,1, 0,2, 0,5, 1, 2} ; τ1 = 40 s, K = 2 (le gain et τ1 sont des facteurs d'échelle : Ms est invariant à K·Kc et à l'échelle de temps).
- demi-largeur relative commune h ∈ {0,1, 0,2, 0,3, 0,4} appliquée au gain, τ1, τ2, retard (variation déclarée via `processVariationPercent`, sans erreurs-types ; avec le bras « quatre clés » τ2 inclus) ;
- objectif ∈ {robust, balanced, performance} ; période d'échantillonnage Ts ∈ {1 s} (le retard minimal 0,05·40 = 2 s ≥ 2·Ts).
Soit 4 × 6 × 4 × 3 = 288 cas ; les cas refusés par le moteur (aucun réglage) sont comptés et exclus de l'évaluation.

Pour chaque cas recommandé (réglage `chosen`), le **vrai pire cas** est estimé sur un **maillage intérieur dense** de la boîte : 9 points par axe (bords, milieux et intérieur ; 9³ = 729 plantes sans τ2, 9⁴ = 6 561 avec τ2 variable), évalué avec **les deux mêmes mesures que le moteur** : Ms continu (`analyze`) et Ms de la boucle échantillonnée (`worst_peak_sensitivity`, pire des deux discrétisations de l'intégrale). Un second maillage indépendant (décalé : 8 points par axe, en milieux de mailles, sans aucun sommet) est calculé pour vérifier que le premier ne manque pas de maximum intérieur.

## Critères (figés)
- **C1** : nombre de réglages recommandés dont le pire Ms sur le maillage intérieur dépasse la limite de l'objectif de plus de **1·10⁻⁶** (tolérance numérique seulement), tous cas, toutes familles. 0 attendu pour déclarer « l'évaluation aux coins est suffisante sur ce domaine ».
- **C2** : écart maximal (Ms intérieur − Ms aux coins) sur l'ensemble, et nombre de cas où le maximum intérieur n'est pas au sommet (information : démontre ou non la limite).
- **C3** : localisation du pire intérieur (quel paramètre, intérieur de face / d'arête), pour les cas de C2 > 10⁻⁶.
**Décisions préalables.** Si C1 > 0 : l'hypothèse « sommet » est réfutée sur ce domaine ; le moteur évaluera en plus des points intérieurs (maillage à 3 points par axe : sommets, milieux d'arêtes, de faces, centre ; 27 ou 81 plantes) ; le nouveau jugement fait l'objet d'un **second protocole** sur de nouvelles plantes (grille décalée) avant adoption. Si C1 = 0 mais C2 > 0 (maximum intérieur non nul mais sous la limite) : les coins sont déclarés suffisants **sur la grille testée** seulement, avec la marge observée publiée. Si C1 = 0 et C2 = 0 : suffisant sur la grille testée. Dans tous les cas, **aucune extrapolation hors grille** n'est affirmée (variations > 40 %, retards > 2 τ1, τ2/τ1 > 0,6 non couverts) ; le moteur n'ayant pas de preuve de monotonie, la note de limite reste affichée.
Aucun seuil ni limite d'objectif modifié.

## Limites
Plantes linéaires, paramètres indépendants dans une boîte rectangulaire (pas de corrélation entre estimations) ; Ms seul (ni marge de gain/phase ni performance) ; ≠ qualification industrielle.
