# Résultats F28 — intégration de G2 (variance de Bartlett) dans la porte du moteur — 2026-12-05

Protocole : `protocole-integration-porte-bartlett-F28.md`, pré-enregistré et poussé avant toute modification du moteur (7bee7a3). Critères figés non modifiés. Synthétique, non qualifié industriellement.

## Changement de moteur
`validation_gate` **1.2.0** : politique `RESIDUAL_VARIANCE` (`"bartlett"` par défaut, `"fisher"` = 1.1.0 historique ; `legacy_policies` sélectionne `fisher`). Aucun autre seuil modifié. 704 tests moteur OK (4 ignorés comme avant), dont 4 nouveaux (seuil de Bartlett à la main, égalité avec Fisher à ρ = 0 et jamais plus strict, bascule historique, bancs F28 sous politiques adoptées). L'assertion du test Fisher existant est inchangée (politique `fisher` explicite). **Correction de harnais découverte en cours de route** : `test_bench_policies` ne restaurait pas la nouvelle politique après l'import des bancs historiques (fuite vers les tests suivants) ; restauration étendue, aucune assertion affaiblie. Les bancs F28 forcent `bartlett` (l'import de `run_factorial` installe `fisher`), l'assertent et l'inscrivent dans chaque ligne (`residualVariance`, `gateVersion`).

## Exécution et intégrité
Run 47507586749, code épinglé 2c821cb, arbre `engine` ec3ec36e (modifié), 16 lots par campagne. Artefacts `camp-f28a-2c821cb4-final-…` (id 15929063686) et `camp-f28b-2c821cb4-final-…` (id 15929445064), SHA-256 identiques aux condensats GitHub. `verify` : F28a 3 200/3 200, F28b 2 400/2 400 ; 0 manquant, 0 doublon, 0 plantage, 16 provenances compatibles chacun, politique `bartlett` dans 100 % des lignes. Contrôle de graine : 0 cas (pas de graine locale). Reproductibilité : 10 cas par campagne recalculés (graine 2813), **0 écart**.

## Critères
| Critère | Résultat | Verdict |
|---|---|---|
| **E1** équivalence (40 cas de F27, moteur par défaut sans patch) | 40/40, 0 écart | **satisfait** |
| **E2** R1 de F21 (rejeu à l'identique, 3 200 cas) | **0/2 727 inaptes [0 ; 0,135 %]** (F21 : 0/2 726) | **satisfait** |
| **E2** R2 de F21 | **aucun cas** (F21 : aucun) | **satisfait** |
| **E3a** AR(1), données neuves 90000–90099 | **0/555 [0 ; 0,66 %]**, n ≥ 367 | **satisfait** |
| **E3b** blanc, données neuves | **0/2 013 [0 ; 0,18 %]** | **satisfait** |

Informations : référence P0 de F21 rejouée 37/2 728 (F21 : 37/2 727) ; 27 refus P1 (F21 : 28). **Issue différente de F21 pour 3 cas sur 3 200** (I2/L5/SNR50/84086, I2/L8/SNR50/84165, I2/L3/SNR20/84103) : en bruit blanc, la structure retenue passe de IPDT à Intégrateur ; les trois réglages restent non inaptes (dont un cas refusé par F21 et recommandé robuste ici, non inapte). Abstentions sur données neuves : blanc 99/2 124 (4,7 %), **AR(1) 1 462/2 124 (68,8 %)**. Recommandations P0 seules inaptes (hors critères) : blanc 26/2 014, AR(1) 6/591.

## Limites (défavorables, publiées)
1. **Couverture AR(1) encore de 31 % seulement** (68,8 % d'abstentions) : les autres motifs de rejet (`validation_rmse`, `parameter_bound`, `short_horizon`, queue d'intégrateur) restent à instruire.
2. La non-régression n'est établie que pour F21 (I1/I2, blanc, SNR 20/50) ; les campagnes FOPDT, SOPDT, F25 (AR(1), SNR 200), etc. **ne sont pas rejouées sous 1.2.0** et restent non réexaminées sous Bartlett.
3. La sécurité des recommandations P0 seules n'est pas démontrée (26/2 014 inaptes en blanc) : elle repose sur la chaîne P1 (robustesse estimée).
4. Synthétique, I1/I2, bruit blanc et AR(1) 0,9 gaussien ; ≠ qualification industrielle.

## Décision (règle préalable)
E1, E2, E3a, E3b satisfaits ⇒ **intégration confirmée : G2 (Bartlett) est le défaut de `validation_gate` 1.2.0**. Prochaines tâches : rejeu de non-régression des autres campagnes sous 1.2.0 (FOPDT/SOPDT, F25), puis instruction des autres motifs d'abstention en bruit coloré.

Données : `donnees-recourse/f28a.jsonl.gz`, `f28b.jsonl.gz` ; chiffres : `resultats-integration-porte-bartlett-F28-E2.json`, `-E3.json`.
