# Résultats — région de confiance de profil pour l'intégrateur avec inertie (W8-IPDT2, protocole `protocole-profil-IPDT.md` + addendum 1) — 2026-12-01

Exécution du protocole figé (indices 22000–22099 ; I2 × 3 durées × 3 SNR ; 900 cas, 696 identifiés et acceptés par la porte, dont 537 avec erreurs-types locales ; aucun doublon, aucun plantage). Politiques **adoptées** du moteur (bruit coloré, orientation). Données : `donnees-recourse/w8ipdt2-profil-ipdt.jsonl.gz`.

## Verdict : P2 NON adoptée (R3 : aucun bénéfice) — la région est cependant bien calibrée
| Critère | Résultat | Seuil | |
|---|---|---|---|
| **R1** la vérité (τ, θ) est dans la région | 672/696 = 96.6 % [94.9 ; 97.8] (SNR 20 / 50 / 200 : 100.0 / 99.1 / 91.1 %) | borne inf. ≥ 92 % | satisfait |
| **R2** inaptes parmi les recommandations de P2 | 0/422 = 0.0 % [0.0 ; 0.9] | borne sup. ≤ 1 % | satisfait |
| **R3** recommandations sûres P2 / P1 | 422 / 427 = 0.988 | ≥ 1,20 | **non satisfait** |
P1 (politique actuelle) : 0/427 = 0.0 % [0.0 ; 0.9] inaptes sur 427 recommandations ; P2 : 422 recommandations.

## Lecture
1. **La région de profil est calibrée (96,6 %) mais ne permet pas plus de réglages** : avec la politique de bruit coloré **adoptée** (W9b), la politique actuelle P1 recommande déjà dans 427 cas sur 696 acceptés par la porte (61 %), sans inapte. Les cas restants sont refusés par **les deux** politiques : la boîte d'incertitude correspondante exclut le modèle ou aucun réglage ne respecte l'objectif sur toute la boîte (causes du refus de P2 : {'refused:parameter_uncertainty_excludes_the_model': 251, 'refused:no_tuning_meets_the_objective_on_the_uncertainty_set': 23}). Le refus n'est donc pas un artefact de l'absence d'erreurs-types : **les paramètres de ces essais ne sont pas assez déterminés pour un réglage robuste**, ce que la région quantifie honnêtement (τ et θ à plusieurs dizaines de pour cent).
2. Conséquence : **aucun changement** ; la région reste un outil du moteur (`ipdt.profile_region`, 4 tests) non branché ; pour réduire les refus il faut de meilleures données (essai plus long/ample, SNR), ce que le message de refus recommande déjà.
## Limites
Synthétique ; bruit blanc ; IPDT exact ; aucune donnée réelle.
