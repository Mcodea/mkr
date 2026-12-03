# Protocole pré-enregistré — intégrateurs à faible SNR sur la chaîne de PRODUCTION (F18) — v1.0, 2026-12-03, AVANT le code et l'exécution

## Motif
F17 (`resultats-integrateurs-faible-SNR-F17.md`) : sur la chaîne du banc F1 (orientation v2, candidats {Intégrateur, FOPDT}), 29/2 574 réglages d'intégrateurs sont inaptes (1,13 %, borne 1,61 %), 26 sur I2, tous hors de la boîte d'incertitude, concentrés là où t0/T ≳ 0,4 (analyse exploratoire). La production utilise l'orientation v3 (F3, défaut de `orient_trial`) dont l'ensemble plausible inclut `IntegrateurInertie` (IPDT), famille correctement spécifiée pour I2. La question de sécurité qui s'impose est donc : **la chaîne de production a-t-elle le même risque ?** Hypothèse **H** : avec l'orientation v3 et la comparaison des familles {Intégrateur, IPDT, FOPDT}, les réglages d'intégrateur inaptes sont ≤ 1 % sur ces mêmes cellules.

## Plan
Banc `run_f18.py` : chaîne de `run_factorial3.run_case` (arm **V** = orientation v3 + `family_comparison.compare`, tel que le moteur l'expose à l'application ; arm **A1** = Intégrateur seul si accepté par la porte, équivalent F17, pour la comparaison appariée), politiques **adoptées** (fixées et enregistrées dans chaque ligne), bruit blanc, **I1, I2 × SNR {20, 50} × L {2, 3, 5, 8}**, indices **81000–81199** (200 par cellule, 3 200 cas ; disjoints de F1, F15–F17). Reprise JSONL. Vérité : `evaluate` de `run_factorial` (stabilité exacte, Ms vrai > 2,0 = inapte), comme F3.

## Critères (figés ; Clopper-Pearson bilatéral 95 %)
- **R1 (principal)** : inaptes parmi les réglages recommandés de l'arm V dont la famille retenue est intégrante (`Integrateur` ou `IntegrateurInertie`) : borne supérieure ≤ 1 % ; effectif minimal 367 sans inapte ; sinon « non satisfait » (ou « non évaluable » si effectif < 367).
- **R2 (tous réglages)** : inaptes parmi **toutes** les recommandations de l'arm V (famille quelconque) : taux et borne, information.
- **R3 (non-régression appariée)** : nombre de cas où l'arm V recommande un réglage inapte alors que A1 n'en recommande pas : 0 attendu ; tout cas publié.
- **R4 (couverture, information)** : parts de cas avec recommandation, refus de réglage (`tuning_refused`) et abstentions, pour V et A1, par famille vraie et strate (SNR, longueur).
**Décisions préalables.** R1 satisfait ⇒ le résidu de F17 est un artefact de la chaîne de banc F1 ; la chaîne de production est bornée sur ces cellules ; aucune modification du moteur. R1 non satisfait ⇒ défaut de production sur intégrateurs à essai court : une correction **justifiée** (par exemple refus ou signalement « robustesse non établie » des intégrateurs dont l'essai n'établit pas la rampe, jugée sur une quantité déjà estimée et non sur un seuil nouveau) fait l'objet d'un **troisième protocole** sur de nouveaux indices avant toute adoption. Aucun seuil, aucune limite, aucun critère modifié ; tout résultat défavorable est publié.

## Limites
Synthétique, bruit blanc, I1/I2 ; I2 = intégrateur + une constante de temps ; ≠ qualification industrielle.
