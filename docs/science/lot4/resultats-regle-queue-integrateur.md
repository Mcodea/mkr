# Résultats — règle de queue de l'intégrateur (W3, protocole `protocole-regle-queue-integrateur.md` v1.0) — 2026-11-30

Exécution du protocole figé (commits `9ff9219` (protocole) à `5b66f54`, tous antérieurs à l'exécution) : 134,400 essais synthétiques (7 procédés × 4 durées × 4 SNR × 3 bruits × 4 perturbations × 100 tirages, indices 8000–8099), 0 plantage, 28,831 essais illisibles par `read_step` (refus **antérieur** à toute règle de queue, comptés « non admis » pour toutes les règles). Données : `donnees-recourse/w3-regle-queue.jsonl.gz` ; chiffres : `resultats-regle-queue-integrateur.json`. Analyse : `analyze_tailrule.py`.

## Verdict : R1 n'est PAS adopté (T2 non satisfait) ; R0 reste en place
| Critère | Résultat | Seuil | |
|---|---|---|---|
| T1 fausse admission (blanc, L≥5, SNR≥20) | 0/3000 = 0.0 % [0.0 ; 0.1] | borne sup. ≤ 1 % | satisfait |
| **T2 détection (blanc, L≥5, SNR≥50)** | **587/800 = 73.4 % [70.2 ; 76.4]** | **borne inf. ≥ 90 %** | **NON satisfait** |
| T3 fausse admission, bruit AR(1) φ = 0,9 | 0/3000 = 0.0 % [0.0 ; 0.1] | borne sup. ≤ 1 % | satisfait |
| T4 détection R1 − R0 | +23.6 points [+18.9 ; +28.4] | borne inf. ≥ −1 point | satisfait |
| T5 fausse admission R1 − R0 | +0.0 points [+0.0 ; +0.0] | borne sup. ≤ +1 point | satisfait |

## Tableau comparatif (mêmes essais)
| Règle | Fausse admission (blanc) | Fausse admission (AR 0,9) | Détection des intégrateurs (blanc) |
|---|---|---|---|
| R0 (règle actuelle, tolérance proposée) | 0/3000 = 0.0 % [0.0 ; 0.1] | 0/3000 = 0.0 % [0.0 ; 0.1] | 398/800 = 49.8 % [46.2 ; 53.3] |
| R0 avec facteur ×0,3 | 0/3000 = 0.0 % [0.0 ; 0.1] | 65/3000 = 2.2 % [1.7 ; 2.8] | 794/800 = 99.2 % [98.4 ; 99.7] |
| R0 avec facteur ×3 | 0/3000 = 0.0 % [0.0 ; 0.1] | 0/3000 = 0.0 % [0.0 ; 0.1] | 27/800 = 3.4 % [2.2 ; 4.9] |
| **R1 (tail_test, erreur-type robuste)** | 0/3000 = 0.0 % [0.0 ; 0.1] | 0/3000 = 0.0 % [0.0 ; 0.1] | 587/800 = 73.4 % [70.2 ; 76.4] |
| R1n (erreur-type MCO) | 0/3000 = 0.0 % [0.0 ; 0.1] | 0/3000 = 0.0 % [0.0 ; 0.1] | 584/800 = 73.0 % [69.8 ; 76.0] |
| R2 (orientation v2) | 18/3000 = 0.6 % [0.4 ; 0.9] | 143/3000 = 4.8 % [4.0 ; 5.6] | 753/800 = 94.1 % [92.3 ; 95.7] |

## Ce que l'étude montre
1. **La règle actuelle R0 est mal calibrée au sens statistique** : avec la tolérance proposée elle ne détecte que la moitié des intégrateurs (T2 = 49,8 %), et la sensibilité à la tolérance est brutale — ×0,3 : détection 99,3 % mais **2,2 % de fausses admissions sous bruit corrélé** ; ×3 : détection 3,4 %. Le résultat dépend donc du réglage saisi, ce que la directive demande d'éviter.
2. **Le test à erreur-type robuste est nécessaire dès que le bruit est corrélé** : à φ = 0,9, détection R1 = 480/800 = 60.0 % [56.5 ; 63.4] contre R1n (MCO) 275/800 = 34.4 % [31.1 ; 37.8] et R2 (orientation v2, MCO) 264/800 = 33.0 % [29.7 ; 36.4] ; R2 admet de plus 143/3000 = 4.8 % [4.0 ; 5.6] d'autorégulants établis (borne supérieure > 1 %). **R2 viole T1 même avec bruit blanc** (18/3000 = 0.6 % [0.4 ; 0.9]) : le critère « pentes égales » de l'orientation v2 est insuffisant en sécurité — à traiter dans W6.
3. **R1 est sûr (aucune fausse admission sur 9 000 autorégulants établis, tous bruits) mais perd la moitié des intégrateurs avec inertie.** Diagnostic (exploratoire, a posteriori, sans modifier la règle) : intégrateur pur I1 : 387/400 admis (96,8 %) ; **intégrateur avec inertie I2 : 200/400 (50 %)**, le reste classé `insufficient_data`. Cause : la condition (b) « pentes égales » suppose une pente constante, alors que la réponse d'un intégrateur avec inertie **accélère** (pente croissante vers k′·A) ; la première moitié a une pente plus faible que la seconde. La règle a été conçue avant que la famille I2 soit exploitée dans la chaîne (W2) ; c'est une erreur de conception de R1, pas du bruit.
4. **Autorégulants non établis** (non comptés dans les critères) : admis par R0 14,3 %, R2 8,3 %, **R1 1,1 %** ; dérives de charge (indiscernables d'un intégrateur en boucle ouverte) : admises par R0 3,5 %, R2 5,4 %, R1 0,3 % ; échelon de perturbation : R0 7,4 %, R2 8,0 %, R1 0,5 %.
5. Illisibles : 28 831 essais (21 %), presque tous `fit_response` (réponse ≤ 4 × tolérance, règle de `read_step`) à bas SNR, **hors du périmètre de W3** (règle de lecture de l'essai, déjà documentée).

## Décision
- **R1 non adopté** (T2). Aucun seuil n'est modifié a posteriori. R0 reste la règle du moteur ; ses défauts (point 1) sont publiés.
- **Suite pré-enregistrée** : la condition (b) de R1 est remplacée, **sur des données neuves** (indices 8100–8199) et **par un protocole distinct figé avant tout code**, par « aucun ralentissement démontré » (un intégrateur avec inertie accélère, un autorégulant décélère — propriété de la réponse, pas un réglage) : `protocole-regle-queue-integrateur-v2.md`. Les données 8000–8099 ne servent pas à valider R3.
- Limites : synthétique ; bruit gaussien AR(1) ; aucune donnée réelle d'intégrateur (W7).
