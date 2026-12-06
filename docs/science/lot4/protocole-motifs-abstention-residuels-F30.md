# Protocole pré-enregistré — motifs des abstentions résiduelles en bruit coloré sous la porte 1.2.0 (F30) — v1.0, 2026-12-06, AVANT le banc et l'exécution

## Contexte
F28/F29 : sous `validation_gate` 1.2.0 (variance de Bartlett par défaut), l'abstention en AR(1) 0,9 est encore ≈ 69 % (blanc ≈ 5 %) et la couverture des recommandations reste ≈ 31 % (`resultats-integration-porte-bartlett-F28.md`, `resultats-non-regression-porte-bartlett-F29.md`). F26 avait désigné `validation_residuals` (99,5 % des abstentions) **avant** la correction de Bartlett. On ignore quels motifs portent les abstentions **restantes** : `validation_residuals` encore, `validation_rmse`, `parameter_bound`, `short_horizon`, queue d'intégrateur, ou une insuffisance réelle d'information. Ce protocole **mesure** ; il ne modifie ni la porte, ni un seuil, ni la chaîne.

## Plan
- Cellules : I1/I2 × SNR {20, 50, 200} × L {2, 3, 5, 8}, **indices neufs 91000–91049** (50 par cellule, 1 200 cas), mêmes générateurs, même plante en bruit blanc et en AR(1) 0,9 (seul le bruit change), bancs de F26 (`run_f26.build26`/`one`) exécutés **sous les politiques adoptées** (`run_f28_common.adopt_f28` : `effective_dof`, résidus sensibles au bruit, variance de Bartlett, porte 1.2.0, vérifié par assertion et enregistré par ligne).
- Mesures par cas et par famille plausible : motifs de rejet (`family_comparison.compare(...)["candidates"][famille]["rejectionReasons"]`, profil de bruit automatique), RMSE de validation, autocorrélation retard 1 des résidus et leurs seuils, nombre d'échantillons de validation.
- Banc : `run_f30.py` (= `run_f26.py` avec `START = 91000`, `COUNT = 50`, politiques adoptées), analyse `analyze_f30.py`, campagne GitHub Actions (CLAUDE.md §7 bis), sans graine locale.

## Critères (figés ; Clopper–Pearson 95 %) — descriptifs, aucune décision d'adoption
- **B1** : taux d'abstention blanc vs AR(1) sous 1.2.0, avec IC.
- **B2** : parmi les abstentions AR(1), part portant chacun des motifs (`validation_residuals`, `validation_rmse`, `parameter_bound`, `short_horizon`, autres), et part où **un seul motif** bloque (retirer ce motif laisserait une famille acceptée) ; motifs combinés publiés.
- **B3** : taux d'abstention AR(1) par strate (famille, SNR, L) et liste des cellules (famille × SNR × L) à abstention ≥ 90 %.
- **B4 (contrôle de sécurité)** : parmi les recommandations émises en AR(1), nombre d'inaptes (`inept`, Ms > 2,0 ou instable) et borne de Clopper–Pearson (P0 et P1-robuste) ; une borne ≤ 1 % n'est démontrée que pour n ≥ 367 sans échec, sinon « non démontrée ».

## Décision préalable (figée avant les résultats)
- Si un motif est **seul bloquant** dans > 50 % des abstentions AR(1), l'étape suivante est **un nouveau protocole** (indices neufs ≥ 92000) pour une correction **justifiée par une référence** de ce motif ; critères de couverture **et** de sécurité (≤ 1 %, n ≥ 367) ; **aucun seuil n'est assoupli pour augmenter la couverture**.
- Si les abstentions se concentrent (≥ 90 %) sur des cellules à essai court (L ≤ 3) à SNR faible, elles sont classées « **données insuffisantes** » (pas « incompatibilité démontrée ») ; l'action est une **assistance à l'essai** (essai plus long, signal plus riche), non une modification de la porte.
- Si aucun motif ne domine, l'écart est publié sans suite de correction ; l'absence de couverture reste « absence de preuve ».

## Limites
Synthétique, AR(1) 0,9 gaussien, I1/I2 ; diagnostic seulement ; l'estimation de σ et du profil de bruit en bruit coloré n'est pas validée ici ; ≠ qualification industrielle.
