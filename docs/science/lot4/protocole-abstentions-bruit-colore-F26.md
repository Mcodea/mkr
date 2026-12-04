# Protocole pré-enregistré — origine des abstentions de la porte en bruit coloré (F26) — v1.0, 2026-12-04, AVANT le banc et l'exécution

## Contexte
F25 : en bruit AR(1) 0,9, 78 % des cas I1/I2 sont des abstentions de la porte, déjà sans D1 (`resultats-integrateurs-bruit-colore-F25.md`). Un diagnostic exploratoire sur 24 cas désigne `validation_residuals` et `validation_rmse`. Ce protocole établit la cause par une mesure appariée, **sans modifier la porte, ses seuils ni la chaîne**.

## Plan
- Cellules : I1/I2 × SNR {20, 50, 200} × L {2, 3, 5, 8}, **indices neufs 88000–88049** (50 par cellule, 1 200 cas), mêmes générateurs que F25 (`run_factorial3.build`).
- Chaque plante est simulée avec le **même tirage** en bruit blanc et en AR(1) 0,9 (même graine de plante ; seul le bruit change), chaîne de production de `run_f19` inchangée, politiques adoptées.
- Mesures par cas et par famille plausible : liste des motifs de rejet de la porte (`validation_gate.reasons`), RMSE de validation / seuil, autocorrélation retard 1 des résidus / seuil, présence d'une sélection.

## Critères (figés ; Clopper–Pearson 95 %) — descriptifs, aucune décision d'adoption
- **A1** : taux d'abstention en blanc vs AR(1), avec IC ; l'écart est publié.
- **A2** : part des abstentions AR(1) où le rejet comporte `validation_residuals`, `validation_rmse`, ou les deux ; part où la famille serait acceptée sans ce motif.
- **A3** : pour les cas abstenus en AR(1) mais non en blanc, ratio médian (P10–P90) de l'autocorrélation retard 1 observée à son seuil.
- **A4 (contrôle de sécurité)** : parmi les cas où une recommandation est émise en AR(1), nombre d'inaptes (vérité `inept`, Ms > 2,0 ou instable) avec borne de Clopper–Pearson.

## Décision préalable
Si A2 désigne `validation_residuals` comme motif dominant (> 50 % des abstentions AR(1)), l'étape suivante est un **nouveau protocole** (sur indices neufs ≥ 89000) pour une correction **justifiée par une référence** (autocorrélation des résidus sous bruit AR(1), degrés de liberté effectifs : Bartlett 1946 ; Box–Jenkins) ; **aucun seuil n'est assoupli pour augmenter la couverture**. Si `validation_rmse` domine, l'analyse portera sur l'estimation de σ en bruit coloré. L'absence de couverture n'est pas une incompatibilité démontrée : les cas restent « données insuffisantes ».

## Limites
Synthétique, AR(1) 0,9 gaussien, I1/I2 ; diagnostic seulement ; ≠ qualification industrielle.

## Addendum 1 (2026-12-04, avant le banc et l'exécution)
Les motifs de rejet sont lus dans `family_comparison.compare(...)["candidates"][famille]` (`rejectionReasons`, `validationRmse`, `validationResidualLagOne`, `samples`), c'est-à-dire avec le profil de bruit automatique de la chaîne de production, **pas** par un appel de `validation_gate.reasons` sans bruit. Cas à candidat unique : `reasons(report, criteria, automatic_noise(trials))`. Critères A1–A4 inchangés. Le rejet `parameter_bound` / `short_horizon` (FOPDT) est ajouté aux motifs comptés en A2.
