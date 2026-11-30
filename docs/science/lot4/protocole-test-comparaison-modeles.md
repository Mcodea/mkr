# Protocole pré-enregistré — validité du test de comparaison de modèles sur l'essai de validation (W4, étude E1) — v1.0, 2026-11-30, AVANT le code et AVANT l'exécution

Origine : directive du 2026-11-30, point 4 — « réexaminer la validité du test F sur des résidus appariés et éventuellement autocorrélés ; étudier des alternatives ». Le test actuel (`validation_gate.significantly_better`) compare deux modèles ajustés sur les **mêmes** échantillons de validation par `(RMSE_A/RMSE_B)² > F(n, n)` au niveau 0,99. Ses hypothèses (deux estimations de variance **indépendantes**, résidus blancs) sont fausses ici : les résidus de deux modèles sur la même série sont appariés (donc fortement corrélés) et, quand le modèle est imparfait ou le bruit corrélé, autocorrélés ; de plus les modèles sont **emboîtés** (FOPDT ⊂ SOPDT). L'effet des deux défauts est de signe opposé (appariement : test conservateur ; autocorrélation : test libéral) ; on le **mesure**, on ne le suppose pas.

## 1. Tests comparés (tous unilatéraux, niveau 0,99 : mêmes conditions que le test actuel)
Entrées : erreurs de prédiction e_A (modèle restreint FOPDT), e_B (modèle étendu SOPDT) et prédictions ŷ_A, ŷ_B aux n points de validation fournis par le moteur (au plus 500 points régulièrement espacés).
- **F** (actuel) : (RMSE_A/RMSE_B)² > F_{0,99}(n, n).
- **DM-HLN** : Diebold & Mariano (1995), différentielle de pertes d_t = e_A,t² − e_B,t², variance de longue période de Newey-West (noyau de Bartlett, fenêtre ⌊4 (n/100)^{2/9}⌋), correction de petit échantillon de Harvey, Leybourne & Newbold (1997) (facteur √((n−1)/n), quantile de Student n−1).
- **CW** : Clark & West (2007), conçu pour les modèles emboîtés : f_t = e_A,t² − [e_B,t² − (ŷ_A,t − ŷ_B,t)²], même variance de Newey-West, quantile normal.
Aucun paramètre n'est ajusté ; les fenêtres et niveaux sont ceux ci-dessus.

## 2. Données (indices 9000–9099, 100 par cellule ; générateurs `run_orientation.draw`)
Procédés : **H0** P1 (FOPDT exact : le modèle étendu n'apporte rien) ; **H1** P2 (SOPDT), P3 (chaîne de 3–4 constantes égales) — la vérité nécessite un ordre supérieur ; durée L ∈ {3, 5, 8} ; SNR ∈ {50, 200, 1000} ; bruit blanc / AR(1) φ = 0,5 / φ = 0,9 (variance marginale fixée par le SNR) ; essai d'estimation par échelon +A, essai de validation indépendant par échelon −A·r (r ∈ [0,5 ; 2]). Les deux familles sont ajustées par `fopdt.identify` et `sopdt.identify` ; **seuls les cas où les deux ajustements aboutissent** sont analysés (nombre rapporté par cellule ; les cas non ajustés ne sont pas comptés dans les tests).
**Matérialité (vérité, sans lecture d'un test)** : un cas H1 est « matériel » si l'erreur RMS du modèle FOPDT ajusté, évaluée contre la réponse **sans bruit** de validation, dépasse 1 % de l'amplitude de la réponse ; sinon l'ordre supérieur est négligeable et le cas est rapporté sans critère.

## 3. Critères (figés ; Clopper-Pearson 95 %, comparaisons appariées par bootstrap 95 %)
- **K1 taille, bruit blanc** (cas H0, SNR ∈ {50, 200, 1000}, L ∈ {3, 5, 8}) : taux de « B significativement meilleur » ; borne supérieure ≤ 8 % — **aucun test n'est censé passer le niveau nominal de 1 %** ; la tolérance de 8 % est un plafond pratique pour la fausse escalade vers l'ordre 2.
- **K2 taille, bruit AR(1) φ = 0,9** (cas H0) : même plafond (borne supérieure ≤ 8 %).
- **K3 puissance** (cas H1 matériels, bruit blanc, SNR ≥ 200) : (taux du candidat − taux de F) : borne inférieure du bootstrap ≥ −5 points, **uniquement pour un candidat satisfaisant K1 et K2**.
- **K4 information** : tailles et puissances par bruit, par SNR, par L ; part des cas non ajustés.
**Décision** : (i) si **F satisfait K1 et K2**, F est conservé (aucun changement : le défaut théorique n'a pas d'effet mesurable) ; (ii) sinon, le premier candidat dans l'ordre CW, DM-HLN qui satisfait K1, K2 et K3 remplace F dans `significantly_better` ; (iii) sinon F est conservé et le défaut est publié avec ses taux. Rien n'est modifié après lecture des résultats ; une autre itération exige un nouveau protocole et de nouveaux indices.

## 4. Limites
Synthétique ; bruit gaussien AR(1) ; les prédictions utilisées sont les ≤ 500 points régulièrement espacés fournis par le moteur (décimation : peut réduire la puissance) ; CW suppose l'emboîtement FOPDT ⊂ SOPDT (vrai) mais n'est pas défini pour comparer l'intégrateur et le FOPDT (modèles non emboîtés : DM-HLN y serait la référence ; étude séparée si ces comparaisons doivent être testées) ; aucune donnée réelle.

Références : Diebold & Mariano (1995) J. Bus. Econ. Stat. 13:253-263 ; Harvey, Leybourne & Newbold (1997) Int. J. Forecasting 13:281-291 ; Clark & West (2007) J. Econometrics 138:291-311 ; Newey & West (1987) Econometrica 55:703-708 ; Clopper & Pearson (1934).
