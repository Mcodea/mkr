# Résultats — intégrateurs à faible SNR avec la variation estimée de production (F19) — 2026-12-03

Protocole : `protocole-integrateurs-variation-estimee-F19.md` (commit avant code). Banc `run_f19.py`, analyseur `analyze_f19.py`. 3 200 cas (I1/I2 × SNR 20/50 × L 2/3/5/8, indices 82000–82199), 0 plantage, 0 doublon, 2 863 analysables. Données `donnees-recourse/f19.jsonl.gz`, chiffres `resultats-integrateurs-variation-estimee-F19.json`.

## Résultats (défavorables, publiés)
| Critère | Résultat |
|---|---|
| **R1** inaptes parmi les réglages robustes de P1 (production, E3) | **54/2 744 = 1,97 % [1,48 ; 2,56]** → **NON satisfait** |
| Référence P0 (profil seul, comme F18) | 35/2 727 = 1,28 % [0,90 ; 1,78] |
| **R2** P1 inapte alors que P0 n'a pas d'inapte | **21 cas : NON satisfait** — tous `IntegrateurInertie`, tous des cas où P0 **refusait** (`uncertainty_not_quantified`) |
| Composition de P1 | `Integrateur` 33/2 603 inaptes ; **`IntegrateurInertie` 21/141 inaptes**, dont 21/21 parmi les réglages sans erreurs-types |
| R3 coût | 7 refus de P1 ; 0 réglage indicatif ; 4 refus de P1 sur des cas où P0 recommandait |
| R4 sort des 35 inaptes de P0 | 33 restent inaptes en P1 (robustes), 2 deviennent sûrs |

## Lecture : deux causes distinctes
1. **Défaut de production, corrigé (erratum)** : pour l'IPDT dont l'ajustement ne publie **aucune erreur-type**, le réglage guidé de production refusait (`uncertainty_not_quantified`, politique W8-IPDT adoptée, 0/409 inaptes). L'extension F12 (variation estimée appliquée aussi aux familles « compatibles ») fournit une variation de 8 % (médiane) qui lève ce refus : **21 réglages sur 21 sont alors inaptes** (Ms 2,1 à 5,0). F12 avait été évaluée sur les familles autorégulantes, **jamais sur l'IPDT** ; la variation estimée mesure l'erreur de validation, pas l'incertitude d'un retard et d'une constante de temps mal identifiés. Correction `fitness` 1.2.1 : l'IPDT sans erreurs-types ne reçoit jamais la variation estimée (le refus W8-IPDT est rétabli) ; test déterministe `test_ipdt_without_standard_errors_never_receives_the_estimated_variation`. Vérification sur les 24 cas concernés (relecture, hors critère) : 22 refus `uncertainty_not_quantified` + 2 `unfit` ; **0 réglage**. Avec erreurs-types, l'IPDT est inchangé : 0/120 inapte (0/124 en P0 ; cumul F18 + F19 : 0/256).
2. **Résidu `Integrateur` non résolu** : 33/2 603 inaptes (1,27 %), essentiellement I2 à essais courts (L2/SNR 20 : 21/154). La variation estimée (médiane 3,4 %, max 10,9 %) ne couvre pas l'erreur de spécification (lag non modélisé dans la durée de l'essai) : 33 des 35 inaptes de P0 le restent. **Après correction 1 (calcul a posteriori, non pré-enregistré)** : 33/2 723 = 1,21 % [0,84 ; 1,70] : R1 resterait **non satisfait**.

## Décision
- Correction 1 intégrée (`fitness` 1.2.1) ; aucun seuil modifié.
- Le résidu 2 est un défaut **connu et non corrigé** du réglage d'intégrateurs sur essais courts à faible SNR (surtout intégrateur + lag ; borne supérieure 1,7 %) : documenté dans le registre et à traiter par un protocole de correction justifié (F20).
