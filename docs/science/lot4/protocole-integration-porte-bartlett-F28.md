# Protocole pré-enregistré — intégration de G2 (variance de Bartlett) dans la porte du moteur (F28) — v1.0, 2026-12-05, AVANT toute modification du moteur et toute exécution

## Contexte
F27 (`resultats-porte-residus-bruit-colore-F27.md`) : G2 satisfait S1, S2, S3 et C1 (patch de banc). Règle préalable de F27 : adoption sous réserve d'un protocole d'intégration distinct : le présent protocole.

## Changement de moteur (figé)
`validation_gate` 1.2.0 : nouvelle politique `RESIDUAL_VARIANCE` ∈ {`"bartlett"` (défaut adopté), `"fisher"` (historique G1)}. Avec `"bartlett"`, `residuals_exceed_noise` rejette si `atanh(r) − atanh(ρ) > z₉₉ · sqrt((1/(n−3) + 1/(m−3)) / (1 − ρ²))`, ρ borné à ±0,999 ; avec `"fisher"`, formule inchangée de 1.1.0. Aucun autre seuil modifié (z₉₉, RMSE, retard 1, profil de bruit ≥ 40 points). `legacy_policies.use_historical()` sélectionne `"fisher"` (reproduction des études antérieures). Les bancs F28 enregistrent la politique dans chaque ligne. Test existant `test_fisher_threshold_matches_a_manual_computation` : assertion inchangée, exécutée avec la politique `"fisher"` explicite ; ajout de tests Bartlett (seuil calculé à la main, égalité avec Fisher à ρ = 0, bascule de la politique, version 1.2.0). Tous les tests moteur doivent passer ; aucun test n'est affaibli.

## Critères (figés ; Clopper–Pearson 95 %)
- **E1 équivalence** : 40 cas tirés de F27 (20 « blanc », 20 « AR(1) », graine 2801, parmi les cas analysables) recalculés avec le moteur modifié **par défaut** (sans patch de banc) doivent redonner les lignes `*_G2` publiées : décisions discrètes identiques, flottants à 1e-6. Tout écart ⇒ intégration fautive, publiée et corrigée.
- **E2 non-régression** : rejeu à l'identique de F21 (`run_f28a.py` = banc F21, indices 84000–84199, 3 200 cas) sous le moteur modifié ; les critères **R1 et R2 de F21, inchangés**, sont évalués par `analyze_f19.py` : R1 borne ≤ 1 % (n ≥ 367), R2 aucun cas où P1 inapte et P0 non. Information : nombre de cas dont l'issue P1 ou la structure retenue diffère de F21.
- **E3 sécurité sur données neuves** : `run_f28b.py` = chaîne de production du moteur modifié, I1/I2 × SNR {20, 50, 200} × L {2, 3, 5, 8}, **indices 90000–90099** (2 400 cas, chaque cas en blanc et AR(1) 0,9 sur la même plante, banc F26) : **E3a** AR(1) et **E3b** blanc : inaptes parmi les recommandations robustes de P1, borne ≤ 1 %, n ≥ 367. Information : taux d'abstention par bruit.

## Décision préalable
E1, E2, E3a, E3b satisfaits ⇒ **intégration confirmée** (G2 reste le défaut ; documentation et registre mis à jour). Un critère « non évaluable » (effectif < 367) ou non satisfait ⇒ le défaut est **rétabli à `"fisher"`** par un commit explicite (la politique reste disponible), résultats publiés, analyse du mécanisme avant tout nouvel essai. Aucun seuil n'est modifié pour faire passer un critère.

## Limites
Synthétique, I1/I2, bruit blanc et AR(1) 0,9 ; la non-régression ne couvre que F21 (blanc, SNR 20/50) ; les autres campagnes affectées (FOPDT, SOPDT, etc.) ne sont pas rejouées ici et restent non réexaminées sous G2 ; ≠ qualification industrielle.
