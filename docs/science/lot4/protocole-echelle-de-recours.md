# Protocole pré-enregistré — échelle de recours du réglage (ADR 0011) — v0.1, 2026-11-29, AVANT toute exécution

Statut : **brouillon à confirmer.** Les seuils d'adoption ci-dessous sont des **propositions** (même statut que α = 5 % / 1 % du protocole de validation : niveaux de décision, non seuils scientifiques) ; ils doivent être confirmés par le responsable avant l'exécution. Aucun code de l'échelle n'existe ; rien n'est exécuté. Synthétique ≠ expérimental ; une vérification sur données réelles de boucle ouverte (S03, S04, TCLab) n'est qu'une situation C du protocole directeur §15, jamais une validation du réglage sur procédé.

## Question
Quand le réglage proposé à partir d'un modèle accepté risque d'être **inapte** (instable ou Ms vrai > M_lim sur le procédé vrai), quelle étape de l'échelle — (ii) même modèle, réglage plus robuste ; (i) autre modèle admissible — récupère un réglage apte, sans augmenter le risque de recommander un réglage inapte ?

## Population et vérité
Reprise de `tests/reference/validation_study` (mêmes générateurs, mêmes vérités, mêmes graines séparées en développement/calibration/évaluation) **étendue** à : P5 (Hammerstein), P7 (dérive de gain), bruit plus élevé (×2 de la plage de la tranche 1). Taille : ≥ 528 réglages inaptes en évaluation pour la définition primaire (M_lim = 2,0 ; sensibilité 1,7 / 2,5 / 3,0), dimensionnée à l'étude de tranche 1 ; si non atteinte, publier l'effectif obtenu et la largeur des intervalles, sans conclure au-delà.

## Stratégies comparées (une seule règle chacune, figées avant l'évaluation)
- **A (référence)** : réglage de l'objectif demandé (comportement actuel de `recommend.py`, version 1.2.0).
- **B (étape ii)** : même modèle, objectif `robust` (Ms ≤ 1,4 sur tous les coins) — règle de `recommend.py` inchangée, seul l'objectif change.
- **C (étape i)** : modèle alternatif admissible (SOPDT), réglage à l'objectif demandé.
- **D (étape iii, essai complémentaire)** : non évaluable sans simuler un second essai ; rapportée comme **non évaluée** (pas d'extrapolation).
- Échelle = A, sinon B, sinon C, sinon aucune recommandation. Un réglage identifié comme instable (sur le modèle ou sur un coin) n'est **jamais** recommandé, quelle que soit l'étape.

## Critères d'adoption (propositions)
1. **Récupération** : parmi les réglages inaptes de A, part rendue apte par B ; borne inférieure de l'IC de Clopper-Pearson à 95 % ≥ 50 %.
2. **Sécurité (non-infériorité)** : P(recommander un réglage inapte) pour l'échelle ≤ celle de A + 0,01, et ≤ 5 % (niveau conservateur 1 % présenté à part).
3. **Coût en disponibilité** : part de refus / « aucune recommandation » de l'échelle, avec IC à 95 %, rapportée ; pas de seuil (information de décision), mais toute augmentation > 10 points par rapport à A est signalée comme coût majeur.
4. **Robustesse à la définition** : 1 et 2 tiennent pour M_lim = 2,0 et au moins 2 des 3 définitions de sensibilité.
5. **Effet par plante** : résultats par plante (P1–P7), y compris défavorables ; aucune agrégation qui masque une plante où l'échelle dégrade la sécurité.
Toute violation de 1, 2 ou 4 : l'étape concernée n'est pas adoptée et le motif est publié (résultat défavorable inclus).

## Limites annoncées
Les coins d'une boîte d'incertitude estiment le pire cas, ne le garantissent pas ; l'étude est synthétique ; M_lim = 2,0 est conventionnel (plage 1,4–2,0) ; le réglage plus robuste ralentit la réponse (coût de performance mesuré par la perte ITAE, rapportée).

## Suite
Confirmation des seuils par le responsable → implémentation de la règle (wrapper déterministe de `recommend.py`, aucune modification des critères existants) → exécution sur l'évaluation → rapport (`resultats-echelle-de-recours.md`) → seulement ensuite : intégration C# (Advisor), captures CI.
