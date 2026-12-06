# Protocole pré-enregistré — non-régression des campagnes F21, F23 et F25 sous le profil de bruit corrigé (K1) (F32) — v1.0, 2026-12-06, AVANT le banc et l'exécution

## Motif
F31 (`resultats-correction-biais-profil-bruit-F31.md`) : le candidat K1 (`NOISE_AUTOCORRELATION = "marriott_pope"`) satisfait les critères d'adoption sur ses propres cas (I1/I2, L 2–8, SNR 20/50/200, blanc et AR(1) 0,9). Conformément à F31, **aucune adoption par défaut avant la non-régression** : K1 change le profil de bruit de **toutes** les décisions de la porte (y compris les familles SOPDT/FOPDT en bruit blanc) et n'a été mesuré que sur les intégrateurs. Ce protocole rejoue à l'identique trois campagnes de sécurité ; seul le profil de bruit change.

## Plan : rejeu à l'identique, mêmes indices, seul le profil de bruit change
- **F32a** = banc F23 (`run_f23.py` : SOPDT P2/P3/P6 × SNR {20, 50, 200} × L {3, 5, 8}, indices 85000–85221, bruit blanc, 5 994 cas), analyseur `analyze_f23.py` **inchangé**.
- **F32b** = banc F25 (`run_f25.py` : I1/I2 × SNR {20, 50, 200} × L {2, 3, 5, 8}, bruit AR(1) 0,9, indices 87000–87199, 4 800 cas), analyseur `analyze_f19.py` **inchangé**.
- **F32c** = banc de F28a (rejeu de F21 : I1/I2, indices 84000–84199, bruit blanc, SNR 20/50, 3 200 cas), analyseur `analyze_f19.py` **inchangé**.
- Politiques adoptées de F28 (Bartlett, porte 1.2.0) **plus** `NOISE_AUTOCORRELATION = "marriott_pope"`, forcées, assertées et inscrites dans chaque ligne (`run_f31_common.install("marriott_pope")`). Moteur : celui du commit épinglé ; défaut du moteur **inchangé (`raw`)** jusqu'à la conclusion de ce protocole.

## Critères (figés : ceux des protocoles d'origine, évalués par leurs analyseurs)
- **F32a** : S1 (SOPDT robustes inaptes, borne ≤ 1 %, n ≥ 367), S2 (toutes familles ≤ 1 %), S3 (aucun cas P1 inapte et P0 non), comme F23/F29a.
- **F32b** : R1 (inaptes parmi les recommandations robustes de P1, borne ≤ 1 %, n ≥ 367), R2 (aucun cas P1 inapte et P0 non), comme F25/F29b.
- **F32c** : R1 et R2 de F21 (analyseur `analyze_f19.py`), comme F28a.
- **Information (non critère)** : cas dont l'issue (famille retenue, outcome P1) diffère de F29a / F29b / F28a (mêmes clés) ; couverture ; inaptes P0 ; pour chaque cas **nouvellement accepté** par K1, l'inaptitude P1.

## Décision préalable
Les trois jeux de critères satisfaits ⇒ K1 est **adopté par défaut** (`validation_gate` 1.3.0, `NOISE_AUTOCORRELATION = "marriott_pope"` ; historique conservé par `legacy_policies` ; tests unitaires ; documentation). Un critère non satisfait ou non évaluable ⇒ K1 **n'est pas adopté** : le défaut reste `raw`, analyse du mécanisme des cas concernés, publication du rejet ; aucun seuil modifié, aucun critère relâché.

## Limites
Synthétique ; mêmes plantes et indices que les originaux ; F1/F2/F4–F7 et autres campagnes FOPDT non rejouées ; la mise à la borne 0,999 du profil corrigé (10,9 % des cas AR(1) en F31) est un risque de conception non éliminé ; l'écart flottant du recalcul de F31 (4 valeurs > 1e-6) n'est pas instruit ; ≠ qualification industrielle.
