# Protocole pré-enregistré — échelle de recours du réglage (ADR 0011) — v0.1, 2026-11-29 (REMPLACÉ par la v1.0 ci-dessous, figée avant toute exécution)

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


---
# VERSION 1.0 — PROTOCOLE FIGÉ (2026-11-29, écrit AVANT le code du wrapper et AVANT toute exécution de l'étude)

Autorisation : le responsable a validé le lancement (message du 2026-11-29) avec les critères ci-dessous. Ces seuils sont des **critères expérimentaux propres à cette étude**, pas des normes de qualification industrielle ; une réussite synthétique ne constitue **pas** une qualification industrielle indépendante. Après publication de ce document, **aucun critère, seuil, méthode statistique, graine ni règle du wrapper n'est modifié** ; un échec est publié tel quel.

## 0. Écarts à la v0.1 (déclarés)
(a) Le wrapper est **A → B → abstention** ; l'étape « modèle alternatif SOPDT » (C) n'est pas dans le wrapper : sur les données de développement elle a récupéré 0/18 (ADR 0011) et elle exige les essais bruts. C est **mesurée à titre informatif** (bras secondaire) si le temps le permet, sans entrer dans la décision. (b) La population primaire est « tous les cas identifiés où A émet une recommandation » (U) ; la population « porte de validation franchie » (G, déploiement réel) est une analyse secondaire (voir §5) : sur les données de développement, A n'est inapte que 1 fois sur 2 172 cas acceptés, donc le bénéfice **en déploiement** ne peut quasiment pas être démontré ; ce constat est publié, pas masqué.

## 1. Références scientifiques (méthodes)
- S. Skogestad, « Simple analytic rules for model reduction and PID controller tuning », J. Process Control 13 (2003) 291–309 : règles SIMC, famille de réglages, retard effectif (déjà dans `recommend.py`).
- C. Grimholt, S. Skogestad, « Optimal PI-Control and Verification of the SIMC Tuning Rule », IFAC Conference on Advances in PID Control, Brescia, 2012, et « Optimal PI and PID control of first-order plus delay processes and evaluation of the original and improved SIMC rules », J. Process Control 70 (2018) 36–46 : frontière performance/robustesse (IAE de perturbation de charge optimal à Ms donné). **Mesure d'efficacité η** (§4) : rapport entre le gain intégral du réglage émis et le gain intégral maximal atteignable au **même** Ms vrai (la perte de performance due à une robustesse plus grande n'est pas pénalisée ; un réglage lent **sans** gain de robustesse l'est).
- K. J. Åström, T. Hägglund, *Advanced PID Control*, ISA (2006) : Ms comme mesure de robustesse (plage de conception 1,2–2,0) ; gain intégral k_i comme mesure de rejet de perturbation de charge (IAE ≈ 1/k_i pour une réponse bien amortie) ; sensibilité au bruit de mesure.
- M. Morari, E. Zafiriou, *Robust Process Control* (1989) : la robustesse se juge sur l'ensemble d'incertitude.
- Clopper, Pearson (1934) : intervalles exacts de proportions ; Efron (1979) : bootstrap (B = 2 000) pour les différences appariées.
Les coins/échantillons d'un ensemble d'incertitude **estiment** le pire cas, ils ne le garantissent pas (déclaré dans la sortie du wrapper).

## 2. Wrapper (règle figée, sans accès aux paramètres vrais)
Entrées : le rapport d'identification FOPDT (gain, τ, retard, intervalle du retard, erreurs types, points observés/prédits), la période d'échantillonnage, l'objectif demandé ∈ {robust, balanced, performance} (étude : `balanced`), limites d'actionneur déclarées (facultatif). **Aucune** vérité synthétique, aucun résultat de la porte de validation.
1. A = `recommend.calculate` à l'objectif demandé avec le retard supérieur de l'intervalle (comportement actuel). B = même appel à l'objectif `robust` (Ms ≤ 1,4 sur tous les coins).
2. Ensemble de modèles compatibles M : {(K, τ, θ) : SSE_conjointe ≤ SSE(estimé)·(1 + p/(N−p)·F_{p,N−p}(0,95))}, p = 3, tirage uniforme borné par 6 écarts types (échelles 1, 2, 4 jusqu'à ≥ 30 membres, 3 000 tirages par échelle, graine fixe 20261129) ∪ modèle nominal. L'erreur de structure y est incluse par la SSE observée.
3. **Stabilité interne d'abord** : pour chaque candidat et chaque membre de M, stabilité de la boucle **échantillonnée** (polynôme caractéristique exact du maintien d'ordre zéro avec retard fractionnaire, intégrale en Euler avant ET arrière : les deux doivent être stables). Un candidat non stable sur tout M est **écarté sans évaluer son Ms**.
4. Ms du pire membre (boucle échantillonnée, pire des deux discrétisations) ≤ M_adm.
5. Le premier candidat de [A, B] admissible est émis ; sinon **abstention** avec cause et action (essai complémentaire : amplitude, durée, signe, boucle ouverte). Un réglage jugé instable n'est jamais émis.
6. M_adm est la **seule** constante calibrée (§3). Sortie : décision, étape (`requested` / `more_robust` / `abstained`), preuves (nombre de membres, stabilité, Ms pire par candidat), explication et action.

## 3. Données et séparation stricte
Procédés vrais : P1–P4, P6 (tranche 1), P5 (Hammerstein), P7 (dérive de gain) du générateur existant, sans modification (`tests/reference/validation_study`, `evaluate.build_case`). SNR ∈ {10, 20, 50, 200, 1000} (10 = bruit plus élevé, ajouté).
- **Développement** (déjà vu, jamais utilisé pour l'adoption) : indices 0–99 et 1000–1199 de la tranche 1 (résultats T1), toute exploration du wrapper.
- **Calibration** : indices 2000–2099 (100 par cellule population × SNR = 3 500 cas) : fixe M_adm et rien d'autre.
- **Validation indépendante** : indices 3000–3239 (240 par cellule = 8 400 cas), générés par graines déterministes disjointes ; non regardés avant l'exécution du wrapper figé.
M_adm = la plus grande valeur de la grille {1,5 ; 1,6 ; … ; 2,5} telle que, **sur la calibration**, la borne supérieure de Clopper-Pearson (95 %) du risque « recommandation inapte parmi tous les cas » du wrapper soit ≤ 2,5 % (marge sous les 5 % visés) ; si aucune valeur ne convient, la plus petite de la grille. Résultat de la calibration publié.
Un réglage est **inapte** (définition primaire) s'il n'est pas stable sur le procédé vrai par **les deux** méthodes indépendantes (simulation temporelle échantillonnée et critère de Nyquist ; désaccord ou indécidable = inapte, conservateur) **ou** Ms vrai > 2,0. Sensibilité : Ms vrai > 1,7 ; > 2,5 ; > 3,0.

## 4. Mesures sur le procédé vrai (pour A et pour le wrapper, mêmes cas, comparaison appariée)
Stabilité (deux méthodes) ; Ms ; IAE et ITAE d'un échelon de consigne ; temps d'établissement à 2 % ; dépassement ; IAE de rejet d'une perturbation de charge à l'entrée du procédé ; effort de commande (pic et variation totale) ; **condition à actionneur limité** (secondaire, mêmes cas) : limites |u| ≤ 2·|u_∞| déclarées au wrapper, saturation (part de temps), stabilité et IAE avec anti-emballement par intégration conditionnelle ; η = k_i / k_i,max(Ms vrai) (k_i,max par recherche sur grille (K_p, T_i) au même Ms vrai sur le procédé vrai) ; échantillonnage = période du jeu d'essais, déjà dans la vérité (maintien d'ordre zéro). Aucun seuil universel : la lenteur se lit par η (rapport à la frontière) et par les temps rapportés **par famille**.

## 5. Critères d'acceptation (figés ; justification)
Population primaire U = cas où A émet une recommandation. Toutes les proportions : Clopper-Pearson 95 % ; différences appariées : bootstrap percentile 95 % sur les cas.
- **H1 Récupération** : récupérations / cas où A est inapte ; borne inférieure ≥ 50 %. *Justification* : sous 50 % l'étape ne décide pas plus souvent qu'un pile-ou-face ; l'estimation de développement (66,7 % ; IC [41,0 ; 86,7]) rend le critère non trivial. Récupération = A inapte ET wrapper émet un réglage **apte** ; une **abstention n'est jamais une récupération**. Évaluable seulement si ≥ 30 cas inaptes de A en validation ; sinon « non évaluable » (ni succès ni échec) et le wrapper n'est pas intégré.
- **H2 Non-infériorité** : différence de risque (wrapper − A), risque = P(réglage inapte émis) sur tous les cas U ; borne supérieure de l'IC ≤ 0,01. *Justification* : marge déjà adoptée au protocole de validation (≈ un point de pourcentage, négligeable devant α = 5 %).
- **H3 Risque absolu** : borne supérieure du risque du wrapper ≤ 5 % sur tous les cas **et** parmi les recommandations émises (les deux rapportés) ; seuil 1 % présenté à part (non critère d'adoption). *Justification* : niveaux de décision du protocole de validation ; M_lim = 2,0 = borne haute de la plage de conception 1,4–2,0 (Åström & Hägglund).
- **H4 Couverture et abstentions justifiées** : (i) différence de couverture (wrapper − A), borne inférieure ≥ −0,10 ; (ii) **précision des abstentions** : parmi les cas où A émet et le wrapper s'abstient, part où le réglage de A est inapte ; borne inférieure de l'IC **supérieure au taux de base** d'inaptes de A parmi ses recommandations (sinon les abstentions ne valent pas mieux qu'un tirage aléatoire et l'amélioration de risque serait artificielle). *Justification* : les deux critères empêchent d'obtenir un risque plus bas en multipliant les abstentions.
- **H5 Efficacité (pas de lenteur gratuite)** : sur les cas où A et le wrapper émettent tous deux un réglage apte, différence appariée de la médiane de η (wrapper − A) ; borne inférieure ≥ −0,10, et la répartition de η est publiée par famille.
- **H6 Pas de régression masquée** : dans aucune famille de procédés la différence de risque ponctuelle (wrapper − A) n'excède +0,01 ; toute famille où le wrapper fait pire est publiée.
- **H7 Robustesse à la définition** : H1–H3 tiennent pour Ms vrai > 2,0 (primaire) et pour au moins 2 des 3 définitions de sensibilité.
**Règle d'intégration** : l'échelle n'est intégrée que si H1–H7 sont tous satisfaits ; sinon l'algorithme de référence est conservé, le motif est publié, et aucun critère n'est modifié a posteriori. Même en cas de succès : synthétique ≠ expérimental ; aucune qualification industrielle.

## 6. Analyses secondaires déclarées
G (porte franchie) : mêmes mesures, avec mention explicite de l'effectif d'inaptes ; condition à actionneur limité ; bras C (SOPDT informatif) ; par SNR ; temps de calcul du wrapper (pour détecter une régression de performance comme celle d'arx 1.3.0) ; cas qui plantent **enregistrés**, jamais écartés.

## 7. Reproductibilité
Scripts : `tests/reference/validation_study/recourse/` (génération, wrapper, vérité, analyse) ; moteur : `engine/tuning_recourse.py` ; résultats détaillés JSONL + rapport `resultats-echelle-de-recours.md` ; matrice de qualification actualisée ; tests de non-régression Python/C# et CI Windows.
