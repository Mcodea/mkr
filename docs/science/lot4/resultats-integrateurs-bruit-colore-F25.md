# Résultats F25 — D1 en bruit coloré AR(1) 0,9 (intégrateurs I1/I2, SNR 20/50/200) — 2026-12-04

Protocole : `protocole-integrateurs-bruit-colore-F25.md` (pré-enregistré, commit 8dcca91, avant le banc). Critères figés non modifiés. Synthétique, non qualifié industriellement.

## Exécution et intégrité
Campagne GitHub Actions, run 47308821885, commit épinglé 884ce17, arbre `engine` 1578500e (inchangé), 16 lots. Artefact `camp-f25-884ce174-final-run47308821885` (id 15829177835), SHA-256 `6594236c…c13d4` identique au condensat publié par GitHub.
- `verify` : 4 800/4 800 cas distincts, 0 manquant, 0 doublon (dont contradictoire), 0 plantage, 0 structure invalide, 16 provenances compatibles, politiques adoptées (`effective_dof`, résidus sensibles au bruit) dans 100 % des lignes.
- Contrôle de graine : **0 cas contrôlé** (F25 n'a pas de graine locale : rien à contrôler, ce contrôle ne démontre rien).
- Reproductibilité : **10 cas tirés au hasard (graine 2512) recalculés indépendamment avec `run_f25.py --keys` : 0 écart** (flottants à 1e-6). Preuves : `campagnes/preuves/f25-*`.
- 123 cas non analysables (erreur d'identification) : comptés, publiés, hors critères.

## Critères figés
| Critère | Résultat | Verdict |
|---|---|---|
| **R1** inaptes parmi les recommandations robustes de P1 (borne ≤ 1 %, n ≥ 367) | **0/775, IC95 [0 ; 0,475 %]** | **satisfait** |
| **R2** cas où P1 inapte et P0 non | **aucun** | **satisfait** |
| R3 (information) | voir ci-dessous | — |

Référence P0 (sans D1) : 8/840 inaptes (0,95 %) [0,41 ; 1,87 %]. Les 8 inaptes de P0 sont tous rendus sûrs par P1 (robustes, 0 inapte). Structures retenues : Intégrateur 692, IntegrateurInertie 83. Aucune strate (famille, SNR, longueur, famille×longueur×SNR) ne contient d'inapte robuste.

## Résultats défavorables / limites (publiés)
1. **Couverture faible en bruit coloré** : sur 4 800 cas, seules **840 (17,5 %)** recommandations de P0 ; 3 744 abstentions (78 %) existent **déjà sans D1** (porte de validation en bruit AR(1) 0,9) ; 93 cas « unfit ». D1 n'en est pas la cause. À SNR 200 : 279/1 600 recommandations seulement.
2. **Coût de D1** : 151 refus P1 dont 58 recommandations P0 supprimées (6,9 % des 840) et 7 réglages indicatifs ; le rapport de temps de réponse P1/P0 n'est pas calculé par l'analyseur (null) : non mesuré ici.
3. Le critère R1 mesure la sécurité des recommandations robustes, pas l'utilité : une porte qui s'abstient presque toujours est sûre mais peu utile.
4. Bruit AR(1) 0,9 uniquement, I1/I2, bruit gaussien synthétique ; pas d'essais physiques ; SOPDT hors périmètre.

## Décision
R1 et R2 satisfaits ⇒ **D1 confirmé en bruit AR(1) 0,9 et SNR 200 (synthétique)**. Aucune modification moteur. Piste ouverte : cause des 78 % d'abstentions en bruit coloré (porte), à instruire par protocole distinct.

Données : `donnees-recourse/f25.jsonl.gz` ; chiffres : `resultats-integrateurs-bruit-colore-F25.json`.

## Note exploratoire (non pré-enregistrée, aucune décision n'en dépend) — origine des abstentions
Diagnostic sur 24 cas abstenus tirés au hasard (graine 1). **Correction d'une première version** : un premier appel à `validation_gate.reasons` sans profil de bruit ignorait la tolérance W9b ; le diagnostic a été refait avec la comparaison de production (`family_comparison.compare`, profil de bruit automatique), mêmes motifs dominants (`validation_residuals` 77, `validation_rmse` 51, `parameter_bound` 35, `short_horizon` 32 occurrences sur 24 cas ; ex. Intégrateur : autocorrélation des résidus 0,93 contre 0,9 pour le bruit). Porte relue famille par famille : les rejets dominants sont `validation_residuals` et `validation_rmse` pour Intégrateur, IntegrateurInertie et FOPDT ; FOPDT est de plus rejeté par `parameter_bound` et `short_horizon`. L'écart-type de l'AR(1) généré est le même (σ marginal) que celui du bruit blanc : l'abstention n'est donc pas due à un bruit plus fort mais à la structure corrélée, que la porte à résidus tenant compte du bruit (W9b, validé sur d'autres familles) ne compense pas pour les intégrateurs. Hypothèse **non testée** ; à instruire par un protocole distinct sur indices neufs avant toute modification (aucun seuil ne sera assoupli pour augmenter la couverture).
