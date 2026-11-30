# Résultats — incertitude de l'identification des intégrateurs (W8, protocole `protocole-incertitude-integrateur.md` + addendum 1) — 2026-11-30

Exécution du protocole figé : 1800 cas (I1, I2 × 3 durées × 3 SNR × 100 tirages, indices 12000–12099), 1334 identifiés et acceptés par la porte, dont **345 seulement avec erreurs-types publiées** ; 0 plantage. Données : `donnees-recourse/w8-incertitude-integrateur.jsonl.gz`.

## Verdict : aucune politique n'est adoptée (critères figés non satisfaits) — résultat publié
| Politique | Inaptes parmi les recommandations | À SNR 20 / 50 / 200 | Recommandations sûres (vs U0) |
|---|---|---|---|
| **U0** actuelle (nominal sans erreurs-types) | 100/1334 = 7.5 % [6.1 ; 9.0] | 81/499 = 16.2 % [13.1 ; 19.8] / 19/470 = 4.0 % [2.5 ; 6.2] / 0/365 = 0.0 % [0.0 ; 1.0] | 1234 (réf.) |
| **U1** refus sans incertitude | 0/345 = 0.0 % [0.0 ; 1.1] | refus quasi total à SNR 20 et 50 | 345 (ratio 0.28) |
| **U2** intervalle de profil | 11/1334 = 0.8 % [0.4 ; 1.5] | 9/499 = 1.8 % [0.8 ; 3.4] / 2/470 = 0.4 % [0.1 ; 1.5] / 0/365 = 0.0 % [0.0 ; 1.0] | 1323 (ratio 1.07) |

Critères : **V1** calibration de l'intervalle de profil (I1) 744/805 = 92.4 % [90.4 ; 94.2] contre ≥ 92 % pour la borne inférieure → **non satisfait** (90,4 %) ; **V2** sécurité, borne supérieure ≤ 1 % → U1 : 1,1 % (**non satisfait de justesse, n = 345 seulement**), U2 : 1,5 % (**non satisfait**) ; **V3** ratio ≥ 0,80 → U1 0,28 (non satisfait), U2 1,07 (satisfait). Règle de décision figée : ni U2 (V1 et V2 échouent) ni U1 (V2 échoue) → **rien n'est modifié**.

## Lecture
- Le défaut préexistant est confirmé et chiffré : **U0 recommande un régulateur inapte dans 7,5 % des cas (16,2 % à SNR 20)**, parce que les erreurs-types manquent dans 74 % des cas identifiés (avertissements bloquants) et que la recommandation se fait alors sur le modèle nominal.
- **U2 divise l'inaptitude par 10 (7,5 % → 0,8 %) et augmente en même temps le nombre de recommandations sûres (+7 %)** : pas de coût en couverture. Il manque de peu le critère de sécurité (borne 1,5 % > 1 %) et sa calibration (couverture du retard 92,4 % pour un niveau nominal de 95 % ; 90,1 % à SNR 200, 94,4 % à SNR 20).
- **U1 est sûr mais inutile en pratique** (0,28 : il refuse 72 % des recommandations sûres de U0).
- Aucun seuil n'est relâché. Une itération sur **données neuves** avec un niveau de confiance de l'intervalle de profil porté à 99 % (la convention déjà employée par le moteur pour ses tests ; l'écart de calibration observé est la raison, pas un ajustement aux critères) fait l'objet d'un protocole distinct figé avant exécution : `protocole-incertitude-integrateur-v2.md`.

## Limites
Synthétique ; bruit blanc ; IPDT non traité (même défaut probable : 12/151 inaptes en F2) ; SNR défini sur la réponse finale ; aucune donnée réelle.
