# Résultats — résidu des intégrateurs : jugement sur l'ensemble de modèles (F20) — 2026-12-03

Protocole : `protocole-integrateurs-structure-F20.md` + addendum 1 (avant toute exécution de l'étude). Banc `run_f20.py`, analyseur `analyze_f20.py`. 3 200 cas (I1/I2 × SNR 20/50 × L 2/3/5/8, indices 83000–83199), 0 plantage, 0 doublon, 2 876 analysables (324 sans identification possible), politiques adoptées enregistrées. Données `donnees-recourse/f20.jsonl.gz`, chiffres `resultats-integrateurs-structure-F20.json`.

## Résultats
| Critère | D0 (production, fitness 1.2.1) | **D1 (ensemble de modèles)** | D2 (rampe non établie) |
|---|---|---|---|
| **S1** inaptes / réglages recommandés | 35/2 738 = 1,28 % [0,89 ; 1,77] → non satisfait | **0/2 737 = 0 % [0 ; 0,135 %] → satisfait** | 5/2 657 = 0,19 % [0,06 ; 0,44] → satisfait |
| **S2** inapte alors que D0 non inapte | — | **0** | 0 |
| S3 faux refus (réglages sûrs de D0 devenus refus, sur 2 704) | — | **2** | 51 |
| S3 inaptes de D0 devenus refus | — | 0 (les 35 sont **ralentis** et sûrs) | 30 |
| S3 rapport des constantes de temps de boucle (médian ; P10–P90 ; max) | 1 | **2,44 ; 1,95–3,05 ; 7,45** | 1 |

Par famille vraie : I1 (pur) D0 2/1 428 → D1 0/1 426 ; I2 D0 33/1 311 → D1 0/1 311. Par longueur : D0 inaptes L2 25, L3 8, L8 2 ; D1 0 partout. Les 35 inaptes de D0 sont sauvés par un décalage de 5 à 9 crans de la grille des multiples.

## Lecture
- **D1 satisfait S1 et S2 ; D2 aussi mais avec 51 faux refus et un résidu (5 inaptes)** : règle préalable → **D1 adopté** (borne supérieure du taux d'inaptes 0,135 % contre 1,77 % pour D0, sur ces cellules).
- **Coût (publié, S3)** : D1 ralentit **presque tous** les réglages d'intégrateur (inchangés : 2/2 605 ; médiane ×2,44, jusqu'à ×7,45) : la région de profil à 99 % de l'IPDT n'exclut presque jamais un retard de constante de temps sur des essais courts, y compris pour un vrai intégrateur pur (I1), et le jugement porte désormais sur cet ensemble de modèles. C'est le prix d'une robustesse jugée sur la **structure** non exclue par les données et non plus sur le seul modèle intégrateur pur ; il se lit : « avec ces données, un intégrateur pur n'est pas distinguable d'un intégrateur avec constante de temps ; le réglage est donc ralenti ». Un essai plus long réduit l'écart (SNR 50 : médiane ×1,95).
- Limites : synthétique, bruit blanc, une constante de temps (I2), cellules SNR 20/50 × L 2–8 ; D1 mesuré dans le banc, **pas encore dans le moteur** : l'implémentation (moteur + contrat C#) fera l'objet d'un test d'équivalence déterministe et d'une confirmation sur indices neufs (F21) avant d'être déclarée adoptée.
