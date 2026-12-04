# Résultats — confirmation de D1 dans le moteur (F21) — 2026-12-04

Protocole `protocole-confirmation-structure-F21.md` (figé le 2026-12-03 avant exécution, aucun critère modifié). Chiffres : `resultats-confirmation-structure-F21.json` ; données : `donnees-recourse/f21.jsonl.gz` (3 200 lignes) ; analyseur inchangé `recourse/analyze_f19.py`.

## Exécution et intégrité (préalables à l'analyse, tous satisfaits)
- Campagne exécutée par l'infrastructure `campagne.yml` (run GitHub Actions 47189445847, code épinglé `3c10dc1f`, arbre `engine` `1578500e`, Python 3.12, numpy 2.3.5, scipy 1.17.0) : 16 lots parallèles, reprise des 464 cas locaux (graine) + 2 736 cas calculés sur runner.
- `verify` : 3 200 attendus / 3 200 distincts, 0 manquant, 0 hors campagne, 0 doublon, 0 contradiction, 0 plantage, 0 structure invalide, politiques homogènes (`coloredNoise=effective_dof`, `noiseAwareResiduals=true`), 16/16 provenances compatibles (`campagnes/preuves/`).
- Contrôle de la graine locale sur runner : 16 cas recalculés (Python 3.13 local → 3.12 runner), 0 écart (discret exact, flottants à 1e-6). Limite : seuls 16 des 464 cas locaux ont été recalculés ; les autres reposent sur l'identité du code (arbre `engine`), de la graine (fonction de la clé) et sur l'empreinte du fichier.
- Cas inanalysables (erreur d'identification déclarée par le banc) : 336/3 200 ; analysables : 2 864.

## Critères figés
| Critère | Résultat | Verdict |
|---|---|---|
| **R1** inaptes parmi les réglages robustes de P1 | **0 / 2 726**, IC 95 % [0 ; 0,135 %] (≤ 1 %, n ≥ 367) | **satisfait** |
| **R2** P1 inapte alors que P0 ne l'est pas | **aucun cas** | **satisfait** |
| Référence P0 (information) | 37 / 2 727 = 1,36 % [0,96 ; 1,87] | — |
Familles retenues parmi les robustes : Integrateur 2 608, IntegrateurInertie 118.

## Coût et strates (information, publié)
- P1 : 2 726 réglages robustes, 0 indicatif, 28 refus (dont 2 « inaptes à la régulation »), dont 1 refus sur un cas où P0 recommandait. Les 37 réglages inaptes de P0 sont tous devenus des réglages robustes **non inaptes** (aucun refus nécessaire).
- Strates : les 37 inaptes de P0 se concentrent sur I2 (35), SNR 20 (28) et essais courts L = 2–3 (36) — zone annoncée par F17–F20 ; 0 inapte de P1 dans toutes les strates.
- Rapport des constantes de temps P1/P0 : non enregistré dans ce banc (valeur de F20 : médiane 2,44 en banc). Le coût en lenteur de D1 reste donc à mesurer sur la chaîne de production.

## Conclusion et limites
**D1 est confirmé par la chaîne de production réelle** sur les cellules testées (I1, I2 ; SNR 20 et 50 ; L = 2, 3, 5, 8 ; bruit blanc) : aucun réglage robuste inapte sur 2 726, borne haute 0,135 %. Données synthétiques, bruit blanc ; SNR ≥ 200, bruit coloré, perturbations de charge et procédés réels non couverts ; **non qualifié industriellement**.
