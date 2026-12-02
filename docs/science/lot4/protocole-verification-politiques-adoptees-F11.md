# Protocole pré-enregistré — vérification sous politiques ADOPTÉES (F11) — v1.0, 2026-12-02, AVANT le code et l'exécution

Motif : `erratum-politiques-banc.md`. F11 rejoue F9b et F10b avec les **politiques adoptées** (`validation_gate.NOISE_AWARE_RESIDUALS = True`, `fopdt.COLORED_NOISE_POLICY = "effective_dof"`), fixées explicitement dans le banc après tous les imports, vérifiées par assertion à chaque cas et enregistrées dans chaque ligne (`policies`).
## Partie A (bruit blanc ; schéma F9b)
Banc `run_fitness7.py` = `run_fitness2.py` + politiques adoptées ; indices **30000–30099** ; grille F9b (P1, P2, P3, P5, P6 × SNR 20/50/200 × 100 = 1 500 cas) ; bras D0 (chaîne par défaut actuelle) et E2.
Critères = ceux de F9b : **V0** (inaptes de D0 : borne sup. ≤ 1 % tous cas ; parmi SOPDT ≤ 1 % : non évaluable si < 367 recommandations SOPDT sans inapte), **S1** (inaptes de E2 : tous cas et voie « apte », bornes sup. ≤ 1 %), **S2** (couverture E2 − D0 borne inf. ≥ +20 pt pour P2/P3/P6 à SNR 200 réunis et pour P5 avec |κ| ≤ 0,23), **S3** (P1 : couverture ≥ −1 pt, inaptes ≤ +0,5 pt).
## Partie B (bruit AR(1) ; schéma F10b)
Banc `run_fitness8.py` = `run_fitness6.py` + politiques adoptées ; indices **31000–31049** ; φ ∈ {0,5 ; 0,9}, SNR ∈ {50, 200}, ligne de base de 100 points ; 1 000 cas. Critères = ceux de F10b : S1 (E2 : bornes sup. ≤ 1 %), S2 (couverture E2 − D0 borne inf. ≥ −1 pt ; inaptes E2 − D0 borne sup. ≤ +0,5 pt), **V0-AR** (inaptes de D0 : borne sup. ≤ 1 %, si D0 recommande au moins 367 fois ; sinon non évaluable) ; information : couverture de D0 et E2 par plante.
## Décisions
- Si S1 est satisfait dans les deux parties, E2 est confirmé sous les politiques adoptées.
- Si S1 échoue dans une partie, E2 est restreint ou rectifié par un nouveau protocole ; le résultat est publié.
- V0 non satisfait : les décisions W9b, F3, F4–F7 sont réexaminées ; sinon elles restent en vigueur (leurs résultats historiques restent valides pour la chaîne historique).
Aucun seuil modifié après lecture. Limites : synthétique ; AR(1) ; ≠ qualification industrielle.
