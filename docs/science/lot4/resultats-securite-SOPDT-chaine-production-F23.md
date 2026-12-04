# Résultats — sécurité des recommandations SOPDT sur la chaîne de production (F23) — 2026-12-04

Protocole `protocole-securite-SOPDT-chaine-production-F23.md` (figé avant l'analyseur `recourse/analyze_f23.py` ; aucun critère modifié). Chiffres : `resultats-securite-SOPDT-chaine-production-F23.json` ; données : `donnees-recourse/f23.jsonl.gz` (5 994 lignes).

## Exécution et intégrité (satisfaites avant toute analyse)
Infrastructure de campagnes, run GitHub Actions 47296081599, code épinglé `574a6fe`-précédent (`code_commit` du manifeste `campagnes/f23.json`), arbre `engine` `1578500e`, Python 3.12, numpy 2.3.5, scipy 1.17.0 : 16 lots, **5 994 attendus = 5 994 distincts**, 0 manquant, 0 doublon, 0 contradiction, 0 plantage, 0 structure invalide, politiques adoptées homogènes, 16/16 provenances compatibles, aucune graine locale (tout calculé sur runner) (`campagnes/preuves/`). Cas inanalysables (erreur d'identification) : 459 ; abstentions du moteur : 1 975 ; analysables 5 535.

## Critères figés
| Critère | Résultat | Verdict |
|---|---|---|
| **S1** inaptes parmi les recommandations robustes de P1 retenant **SOPDT** | **1 / 1 092** (0,09 %), IC 95 % [0,002 % ; **0,51 %**] ; effectif ≥ 367 | **satisfait** |
| **S2** toutes familles (FOPDT 2 466 + SOPDT 1 092) | **1 / 3 558** (0,03 %), IC [0,0007 % ; 0,16 %] | **satisfait** |
| **S3** P1 inapte alors que P0 ne l'est pas | **aucun cas** | **satisfait** |
| Référence P0 (information) | 3 / 3 559 (0,084 %) [0,017 ; 0,25 %], tous SOPDT | — |

## Cas inapte restant (publié)
Un réglage SOPDT robuste est inapte : **P6, L = 3, SNR 20, indice 85001, Ms vrai = 2,22 > 2,0** (stable). P0 l'est aussi (aucun cas de P1 inapte hors P0). P6 est la plante d'ordre supérieur du générateur ; l'essai court (L = 3) à SNR 20 est la strate où l'identification est la plus fragile (seuls 41/201 cas y ont reçu une recommandation robuste, les autres refus/abstentions). Le cas est la seule violation sur 3 558 ; il n'infirme pas le critère (borne ≤ 1 %), mais **la strate P6/SNR 20/L 3 reste la plus exposée** et devra être surveillée par tout lot futur.
Coût : P1 recommandations robustes 3 558, 0 indicative, 2 refus (« inaptes à la régulation »), dont 1 sur un cas où P0 recommandait ; P1 retire 2 des 3 inaptes de P0.

## Conclusion et limites
**La sécurité (≤ 1 %) des recommandations SOPDT robustes de la chaîne de production est démontrée sur ces cellules synthétiques** (plantes P2/P3/P6, SNR 20/50/200, L = 3/5/8, bruit blanc) ; l'écart de F12/F13 (effectif < 367) est comblé. Elle n'est pas démontrée hors de ces cellules (bruit coloré, perturbation de charge, retards > 2 τ1, SNR < 20) ni sur procédés réels ; **≠ qualification industrielle**.
