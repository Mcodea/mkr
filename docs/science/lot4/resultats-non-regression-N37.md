# Résultats N37 — non-régression de K-B sur F1–F7 et la chaîne FOPDT F9–F13

Protocole : `protocole-non-regression-K-B-N37.md` (commit ee871b9, avant code). Moteur avant K-B `1799124`, moteur après : tête de branche. 18 bancs × 40 clés (graine 37), mêmes bancs et indices d'origine. Chiffres : `resultats-non-regression-N37.json` ; lignes : `donnees-recourse/n37.jsonl.gz`.

## Verdict
| Critère | Résultat |
|---|---|
| Intégrité (effectifs égaux, 0 doublon, 0 plantage) | satisfait |
| **A-identité** (F1, F2, F3, F4, F5, F6, F7 : 0 écart) | **satisfait** : 7 bancs, 280 cas, 0 écart (discret exact, flottants 1e-6) |
| **B-stabilité** (0 instable parmi les recommandations courantes, F9–F13) | **satisfait** : 0 instable sur 10 bancs (541 recommandations) |
| B-perte (information) | 0 réglage sûr perdu ; 0 nouveau réglage sûr ; inaptes `run_fitness` (F9) 2 → 0 ; 0 → 0 ailleurs |

Les bancs du groupe B diffèrent comme attendu (5 à 20 cas sur 40 par banc : boîte de retard plus large), sans conséquence de sécurité sur l'échantillon.

## Résultat défavorable à publier (non dû à K-B)
`run_factorial` (F2) contient **18 recommandations instables sur 210** (18 inaptes), **identiques avant et après K-B** : ce sont les chemins historiques sans erreurs-types (A1 intégrateur, politiques historiques), déjà documentés par F2 et traités depuis par l'incertitude de l'intégrateur (W8, F19+). Ce banc n'est pas la chaîne de production actuelle ; il n'entre pas dans B-stabilité (le protocole la limitait au groupe B). Ces cas ne sont pas masqués.

## Décision (règle figée)
A-identité et B-stabilité satisfaits : K-B est **non régressif sur ces campagnes au niveau de l'échantillon**. Les verdicts d'origine ne sont pas ré-évalués (échantillon de 40 clés, bornes de Clopper-Pearson non évaluables).

## Limites
Échantillon de 40 clés par banc (identité non démontrée sur la totalité) ; synthétique ; aucune qualification industrielle ; l'absence d'instabilité observée ne démontre pas une stabilité générale.
