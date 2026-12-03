# Résultats — inaptes de F1 sur intégrateurs, bras « profil » (F16) — 2026-12-03

Protocole : `protocole-F1-integrateurs-profil-F16.md` (avant code). Banc F1 (`run_families.py`, option `MKR_F16_PROFILE=1`) via `run_replay.py`, politiques adoptées, indices F1 + 50 000 ; 4 800 cas, 0 plantage. Données `donnees-recourse/f16.jsonl.gz`, chiffres `resultats-F1-integrateurs-profil-F16.json`.

| Mesure (réglages d'intégrateurs, famille `Integrateur` retenue) | Local (F15) | Profil (F16) |
|---|---|---|
| Inaptes (Ms vrai > 2,0 ou instable) | 54/1 099 = 4,9 % [3,7 ; 6,4] | **5/1 100 = 0,45 % [0,15 ; 1,06]** |
| Sous-ensemble « G3 » de l'analyseur | 12/551 | 0/547 (borne 0,67 %) |

- **P1 : NON satisfait** (borne supérieure 1,06 % > 1 % sur l'ensemble ; 0,67 % sur le sous-ensemble G3, mais P1 est défini sur l'ensemble). G1 satisfait, G2 satisfait, G4 satisfait ; G3 et G5 non satisfaits (inchangés).
- **Lecture** : l'hypothèse H est **largement soutenue** (le banc F1 réglait l'intégrateur avec une politique plus dangereuse que la production : inaptes divisés par ≈ 11) mais **pas démontrée à 1 %** : 5 inaptes subsistent à la politique de profil, borne 1,06 %. Cohérent avec W8-v2 (U2b : 0,89 % sur un autre banc). L'écart de F15 est donc en grande partie un artefact de banc ; le risque résiduel de la production sur intégrateurs à faible SNR (≈ 0,5 %, borne ≈ 1 %) reste **non démontré ≤ 1 %**.
- Aucun seuil modifié ; la décision de production (U2b) est inchangée ; le résidu est consigné au registre.
