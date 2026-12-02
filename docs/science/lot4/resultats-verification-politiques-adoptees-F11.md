# Résultats — vérification sous politiques ADOPTÉES (F11, protocole `protocole-verification-politiques-adoptees-F11.md`) — 2026-12-02

Politiques adoptées fixées et vérifiées dans le banc (enregistrées dans chaque ligne : `coloredNoise = effective_dof`, `noiseAwareResiduals = true`). Données : `donnees-recourse/f11a-politiques-adoptees-blanc.jsonl.gz`, `f11b-politiques-adoptees-AR1.jsonl.gz` ; chiffres : `resultats-verification-politiques-adoptees-F11a.json`, `…-F11b.json`.

## Partie A (bruit blanc, 1 500 cas, indices 30000–30099 ; 0 plantage, 0 doublon, 139 sans critères calculables)
| Critère | Résultat | Seuil | |
|---|---|---|---|
| V0 inaptes de D0, tous cas | 0/912 [0 ; 0,40 %] | borne sup. ≤ 1 % | satisfait |
| V0 inaptes de D0, SOPDT | 0/195 [0 ; 1,87 %] | borne sup. ≤ 1 % | **non évaluable** (< 367 recommandations SOPDT) |
| S1 inaptes de E2, tous cas | 0/1 211 [0 ; 0,30 %] | borne sup. ≤ 1 % | satisfait |
| **S1 inaptes de E2, voie « apte »** | **0/315 [0 ; 1,16 %]** | borne sup. ≤ 1 % | **non satisfait formellement : effectif insuffisant (il faut 367 recommandations sans échec)** ; aucun inapte observé |
| S2a couverture E2 − D0, P2/P3/P6 SNR 200 | +48,9 pt [+43,0 ; +54,6] | borne inf. ≥ +20 | satisfait |
| S2b couverture E2 − D0, P5 faible | +88,7 pt [+82,5 ; +94,8] | borne inf. ≥ +20 | satisfait |
| S3 P1 | +0 pt ; inaptes ±0 | ≥ −1 ; ≤ +0,5 | satisfait |
Aucun réglage inapte dans toute la partie A (D0 : 0/912, E2 : 0/1 211). Sous les politiques adoptées, davantage de cas sont couverts directement par la chaîne par défaut (bénéfice de E2 plus modeste qu'avec les politiques historiques : +49 pt au lieu de +59 pt à SNR 200) et moins passent par la voie « apte » (315 au lieu de 443) : c'est la raison du manque d'effectif.
## Partie B (AR(1), ligne de base 100, 1 000 cas, indices 31000–31049 ; 0 plantage, 226 sans critères, 774 analysables)
| Critère | Résultat | Seuil | |
|---|---|---|---|
| S1 inaptes de E2, tous cas | 0/679 [0 ; 0,54 %] | ≤ 1 % | satisfait |
| S1 inaptes de E2, voie « apte » | 0/389 [0 ; 0,94 %] | ≤ 1 % | satisfait (marge mince) |
| S2 couverture E2 − D0 | +48,3 pt [+44,8 ; +51,7] | borne inf. ≥ −1 pt | satisfait |
| S2 inaptes E2 − D0 | 0 [0 ; 0] | ≤ +0,5 pt | satisfait |
| V0-AR inaptes de D0 | 0/305 [0 ; 1,20 %] | ≤ 1 % | non évaluable (< 367) |
**Anomalie de F10b levée** : sous les politiques adoptées, D0 recommande (305 cas, couverture élevée pour P1/P2) au lieu de s'abstenir partout ; la porte sensible au bruit de W9b fonctionne dans ce banc. P5 (non-linéarité) : couverture de E2 de 33 % (21/64, 39/90).
## Verdict
E2 est **confirmé en partie B** et **sans aucun inapte en partie A**, mais le critère S1 « voie apte » de la partie A n'est **pas satisfait formellement** (effectif 315 < 367). Conformément au protocole, E2 n'est pas déclaré confirmé sur la partie A : une étude complémentaire de même schéma sur données neuves (F11c) est pré-enregistrée pour atteindre l'effectif requis. L'état actuel d'E2 dans l'application (estimation automatique de la variation) est inchangé en attendant : aucun inapte n'a été observé (0/1 211 en A, 0/679 en B ; 0/1 890 en cumulé sous politiques adoptées).
## Limites
Synthétique ; AR(1) ; P5 seule non-linéarité ; ≠ qualification industrielle.
