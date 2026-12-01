# Protocole pré-enregistré — aptitude estimée, itération 2 (F9b) : variation entre essais indépendants, et vérification de la chaîne par défaut avec le banc corrigé — v1.0, 2026-12-01, AVANT le code de la nouvelle méthode et AVANT l'exécution

Motifs : (1) F9 (`resultats-aptitude-estimee-F9.md`) : bénéfice très net mais 4 réglages inaptes sur 501 par la voie « apte » (tous P5, κ négatif : l'erreur mesurée sur un seul essai ne borne pas la variation du gain entre points de fonctionnement) ; (2) erratum du banc (`erratum-harnais-sopdt.md`) : la sécurité des réglages issus d'un SOPDT avec erreurs-types n'avait pas été mesurée dans les études précédentes ; banc corrigé.
## Méthode candidate E2 (extension de `engine/fitness.py`, protocole F9 inchangé pour le reste)
Variation estimée ν̂ = max(ε, v_inter) avec : ε = RMSE de validation / R (F9) ; **v_inter** = variation relative **entre les deux essais indépendants** des paramètres ajustés **séparément** sur chacun (même famille ; l'ajustement sur l'essai de validation seul se fait en échangeant les deux essais) : v_inter = max(|K_E − K_V| / ((|K_E| + |K_V|)/2), |τ_E − τ_V| / ((τ_E + τ_V)/2)) (gain et constante de temps ; le retard n'entre pas : son écart relatif est instable pour un retard faible, son incertitude est dans la boîte d'erreurs-types). Aucune constante nouvelle. Aptitude, états, sélection et réglage : comme F9 (ν̂ ≤ 0,5 et réglage robuste « balanced » existant pour ν̂).
## Données (indices 25000–25099, grille F9 : P1, P2, P3, P5, P6 × SNR 20/50/200 × 100 = 1 500 cas ; banc corrigé ; exceptions de réglage interceptées comme « réglage refusé » avec leur cause)
Bras : **D0** (chaîne par défaut actuelle) ; **E2**.
## Critères (figés ; Clopper-Pearson 95 % ; différences appariées par bootstrap 95 %)
- **V0 vérification de la chaîne actuelle (D0)** : inaptes parmi les recommandations de D0 : borne supérieure ≤ 1 % (tous cas) **et** parmi celles dont la famille retenue est SOPDT : borne supérieure ≤ 1 %. S'ils échouent, les décisions d'adoption concernées (W9b, F3) sont rouvertes (nouveau protocole).
- **S1 sécurité de E2** : inaptes parmi les recommandations de E2 : borne supérieure ≤ 1 % (tous cas) et parmi celles de la voie « apte » : borne supérieure ≤ 1 %.
- **S2 bénéfice** : couverture E2 − D0 : borne inférieure ≥ +20 points pour (a) P2, P3, P6 à SNR 200 réunis, (b) P5 avec |κ| ≤ 0,23.
- **S3 non-régression P1** : couverture E2 − D0 ≥ −1 point (borne inférieure) ; inaptes E2 − D0 ≤ +0,5 point (borne supérieure).
**Décision** : si S1–S3 sont satisfaits (et indépendamment de V0, qui peut rouvrir d'autres décisions), E2 devient le critère automatique d'aptitude de la chaîne ; sinon rien n'est modifié et le résultat est publié. Aucun seuil modifié après lecture.
## Limites
Celles de F9 ; la variation inter-essais est estimée sur deux essais seulement ; un seul type de non-linéarité ; aucune donnée réelle.

## Addendum 1 (2026-12-01, avant toute exécution) — précisions de mise en œuvre, aucun critère modifié
- Si l'ajustement sur essais échangés échoue (`ValueError`) ou ne fournit ni gain ni constante de temps comparables, la variation inter-essais n'est pas estimable : famille « données insuffisantes » (`inter_trial_variation_unavailable`), jamais « apte ».
- Intégrateur : seul le gain entre dans v_inter (pas de constante de temps). Les familles « compatibles » (aucun motif de rejet) ne sont pas concernées par l'estimation (réglage sans variation, comme D0 et F9).
- Les plantages d'exécution restants sont consignés comme tels et comptés (jamais supprimés) ; indices 25000–25099 ; graine et construction des cas inchangées (`run_declared.build`).
- Calcul de V0 « SOPDT » : recommandations de D0 dont `selected == "SOPDT"`.
