# Résultats — compromis robustesse / performance par objectif de réglage (F24) — 2026-12-04

Protocole `protocole-compromis-par-objectif-F24.md` (figé avant le banc `run_f24.py` et l'analyseur `analyze_f24.py`) ; chiffres : `resultats-compromis-par-objectif-F24.json` ; données : `donnees-recourse/f24.jsonl.gz`.

## Exécution et intégrité (satisfaites avant analyse)
Infrastructure de campagnes, run GitHub Actions 47300404810, code épinglé `a4a98e49`, arbre `engine` `1578500e`, Python 3.12 : 3 200 attendus = 3 200 distincts, 0 manquant, 0 doublon, 0 contradiction, 0 plantage, 16/16 provenances, politiques adoptées homogènes (`campagnes/preuves/`). Analysables 2 752 ; erreur d'identification 328 ; abstentions du moteur 120.

## T1 — sécurité par objectif (critère figé : borne ≤ 1 %, n ≥ 367)
| Objectif (limite Ms) | recommandations robustes | inaptes | IC 95 % | verdict |
|---|---|---|---|---|
| robuste (1,4) | 2 709 | **0** | [0 ; 0,136 %] | **satisfait** |
| équilibré (1,7) | 2 733 | **0** | [0 ; 0,135 %] | **satisfait** (T2 : l'objectif par défaut reproduit F21 sur indices neufs) |
| performance (2,0) | 2 733 | **0** | [0 ; 0,135 %] | **satisfait** |
Le point de vigilance du protocole (la limite de l'objectif « performance » égale le seuil d'ineptie 2,0, donc sans marge par construction) **n'a produit aucun inapte** : le jugement sur l'ensemble de modèles (D1) fournit la marge. Refus : robuste 43, équilibré 19, performance 19.

## T3 — compromis (information, appariements stables)
| Rapport d'IAE (échelon de consigne) | n | médiane | P10 | P90 | max |
|---|---|---|---|---|---|
| performance / équilibré | 2 664 | **×0,84** | 0,73 | 0,87 | 0,90 |
| équilibré / robuste | 2 345 | **×0,69** | 0,64 | 0,76 | 0,83 |
| performance / robuste | 2 345 | **×0,57** | 0,49 | 0,62 | 0,69 |
Ordre attendu IAE(performance) ≤ IAE(équilibré) ≤ IAE(robuste) respecté dans **2 345/2 345** cas (100 %, IC [99,84 ; 100] %). Choisir un objectif moins exigeant rend la réponse **sensiblement plus rapide** (jusqu'à 43 % d'IAE en moins) sans inapte observé sur ces cellules.

## Conclusion et limites
Sur les cellules testées (I1/I2, SNR 20/50, L 2–8, bruit blanc), **les trois objectifs sont sûrs ≤ 1 %** avec D1 et le compromis est monotone et chiffré ; les valeurs sont reprises dans le guide utilisateur. IAE d'échelon de consigne seulement (ni rejet de perturbation, ni effort de commande) ; synthétique ; ≠ qualification industrielle.
