# Protocole pré-enregistré — intégrateurs à faible SNR avec la variation estimée de production (F19) — v1.0, 2026-12-03, AVANT le code et l'exécution

## Motif
F17 (chaîne du banc F1) 29/2 574 et F18 (chaîne `run_factorial3`, orientation v3, IPDT candidate) 47/2 715 = 1,73 % [1,27 ; 2,30] : réglages d'intégrateurs inaptes à faible SNR sur essais courts, tous des sélections `Integrateur`, jamais `IntegrateurInertie` (0/136), tous hors de la boîte d'incertitude de profil (F17 : 29/29). Or l'application règle les familles « compatibles » avec la **variation estimée** (E3, F12 adoptée, `fitness` 1.2.0 : variation = max(erreur de validation relative, variation inter-essais), jamais abaissée) ; les bancs F17 et F18 ne l'appliquent pas aux intégrateurs. Hypothèse **H** : la chaîne de production complète (E3 appliquée à l'intégrateur sélectionné) ramène les inaptes à ≤ 1 % sur ces cellules, par élargissement de la boîte quand le modèle est mal spécifié, au prix de refus.

## Plan
Banc `run_f19.py`, mêmes cellules que F18 (I1, I2 × SNR {20, 50} × L {2, 3, 5, 8}, bruit blanc), indices **82000–82199** (3 200 cas ; disjoints de F1, F15–F18), politiques adoptées enregistrées. Sélection de la famille identique à F18 (orientation v3, `family_comparison.compare` avec le profil de bruit de production). Deux bras **appariés sur la même sélection** :
- **P0** : réglage avec les erreurs-types de profil seules (comme F18).
- **P1 (production)** : `fitness.assess(famille, rapport, [], Ts, swapped=ajustement sur essais permutés, estimate_compatible=True)` ; état `compatible` avec variation estimée → réglage `recommend.calculate(fitness.guided_payload(..., variation))` ; état `unfit` ou aucun réglage robuste → **refus** ; variation non estimable (`estimationFailure`) → réglage **indicatif** (robustesse non établie : exclu du dénominateur de R1, compté et publié).
Vérité : `run_factorial.evaluate` (stabilité exacte ; Ms vrai > 2,0 ⇒ inapte).

## Critères (figés ; Clopper-Pearson bilatéral 95 %)
- **R1 (principal)** : inaptes parmi les réglages **robustes** de P1 (familles intégrantes) : borne supérieure ≤ 1 % ; effectif minimal 367 sans inapte ; sinon « non satisfait » / « non évaluable ».
- **R2 (non-régression appariée)** : cas où P1 recommande un réglage robuste inapte alors que P0 n'a pas recommandé d'inapte : 0 attendu ; tout cas publié.
- **R3 (coût, information)** : refus ajoutés par P1 par rapport à P0, part des réglages indicatifs, rapport médian des constantes de temps de boucle P1/P0 ; aucun critère d'acceptation.
- **R4 (information)** : strates (famille vraie, SNR, longueur) ; inaptes de P0 devenus refus/indicatifs/robustes-inaptes en P1.
**Décisions préalables.** R1 et R2 satisfaits ⇒ H soutenue pour ces cellules : la chaîne de production est bornée ; le banc F1/F18 n'était pas représentatif ; aucune modification du moteur. R1 non satisfait ⇒ défaut de production sur intégrateurs à essai court non couvert par E3 : un **quatrième protocole** évaluera une correction justifiée (avertissement ou refus lorsque l'essai ne permet pas d'établir la rampe, par une quantité déjà estimée ; pas de seuil nouveau sans référence) sur de nouveaux indices ; en attendant, la limite est publiée et le réglage d'intégrateur à faible SNR sur essai court reste présenté avec cette limite. Aucun seuil ni critère modifié ; tout résultat défavorable est publié.

## Limites
Synthétique, bruit blanc, I1/I2 ; ≠ qualification industrielle ; l'état « indicatif » suppose l'affichage de l'interface (R1/R2 de la session : `IsRobustnessEstablished`).
