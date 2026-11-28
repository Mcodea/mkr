# ADR 0011 — Sélection du modèle par aptitude à la régulation et échelle de recours (CONCEPTION, rien d'implémenté)

Statut : **proposition de conception** (2026-11-28). Aucune ligne de code n'existe pour cette ADR. Exigence : arbitrages du client des 2026-11-28 (« ne confonds jamais qualité d'ajustement et aptitude à la régulation » ; « aucun réglage identifié comme instable ne doit être recommandé » ; en cas d'incertitude importante, chercher d'abord un modèle alternatif, un réglage plus robuste ou un essai complémentaire avant de refuser) et protocole directeur §11, §14.

## Constats qui motivent la conception (mesurés, étude LOT 4 tranche 1, synthétique)
- Parmi 18 réglages inaptes (définition primaire Ms ≤ 2,0), le **réglage plus robuste du même modèle** est apte dans 12 cas (66,7 %, IC 95 % [41,0 ; 86,7]) ; le **modèle alternatif SOPDT** dans 0 sur 18.
- Parmi 2 255 modèles refusés par la porte actuelle dont le réglage initial aurait été apte, le réglage plus robuste est apte dans 100 % ; la porte refuse 60,9 % des modèles à réglage apte (coût en disponibilité).
- 16 des 18 inaptes viennent de modèles **exacts** (incertitude due au bruit), 2 seulement d'erreurs de structure.
- L'erreur de structure relative au bruit est le meilleur discriminant observé (AUC ≈ 89 % sur 18 inaptes : non confirmatoire).

## Conception proposée
1. **Entrées** : essais d'estimation/validation, résultats du diagnostic (saturation, pertes de capteur, cadence), boucle ouverte ou fermée (jamais supposée), candidats de modèles (FOPDT, SOPDT, intégrateur, ARX selon les conditions d'application).
2. **Ensemble des modèles compatibles** : candidats dont la porte est franchie, plus (à étudier) ceux dont l'erreur reste dans le bruit estimé sans modèle (voir `arx_criteria.py`, non adopté seul).
3. **Évaluation par aptitude, pas par ajustement** : pour chaque candidat admissible, calculer le réglage robuste (objectifs 1,4 / 1,7 / 2,0 déjà implémentés) et en juger la **stabilité et le Ms sur l'ensemble des modèles compatibles** (pas seulement le modèle nominal). Les coins d'une boîte d'incertitude restent une **estimation**, pas une garantie de pire cas (à déclarer dans la sortie).
4. **Échelle de recours** (ordre fixé) : (i) autre modèle admissible dont le réglage est stable et robuste sur l'ensemble ; (ii) même modèle, réglage plus robuste (objectif 1,4) ; (iii) essai complémentaire précis (diagnostic → quel essai : amplitude, durée, signe, boucle ouverte) ; (iv) **aucune recommandation**, avec cause. Un réglage identifié comme instable n'est jamais proposé.
5. **Sortie** : `Advisor` (déjà présent en Core, 7 conclusions) alimenté par ces verdicts, avec explication et action ; l'utilisateur ne règle aucun seuil statistique.
6. **Pré-enregistrement avant implémentation** : critères d'adoption sur l'étude synthétique étendue (P5 Hammerstein, P7 dérive de gain, bruit plus élevé) dimensionnée pour ≥ 528 inaptes par définition retenue (§ rapport tranche 1), puis vérification sur données réelles de boucle ouverte (S03, S04, TCLab) sans prétendre à une validation expérimentale du réglage (situation C du protocole §15).

## Risques
Complexité de décision et faux sentiment de sécurité si les coins sont présentés comme garantie ; abstention excessive (coût en disponibilité) ; dépendance à la qualité du diagnostic. Aucun de ces risques n'est levé par cette ADR.

# ADR 0009 — question ouverte à arbitrer (sémantique de la « configuration active »)
La décision du client définit l'obsolescence par changement d'une **dépendance active** (jeu de données actif, fenêtre d'identification, etc.). Mais l'application conserve plusieurs études pour comparaison. Si « calculer une étude avec une autre fenêtre » met à jour la fenêtre *active*, les études antérieures à fenêtre différente deviennent obsolètes et leurs réglages en aval sont bloqués : cohérent avec la décision, mais potentiellement pénible pour l'utilisateur qui compare. **Arbitrage nécessaire** avant de câbler l'écriture (LOT 1 tranche 3) : (a) la configuration active = la dernière sélection de l'utilisateur (comportement strict) ; (b) la configuration active est propre à chaque *étude* (une étude n'est obsolète que si SES entrées sont modifiées ou retirées) ; (c) un hybride (strict pour les données importées et leurs colonnes/unités, par étude pour les fenêtres et méthodes). Recommandation : (c).
