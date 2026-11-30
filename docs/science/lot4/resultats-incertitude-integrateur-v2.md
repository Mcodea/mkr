# Résultats — incertitude de l'identification des intégrateurs, itération 2 (W8 v2, protocole `protocole-incertitude-integrateur-v2.md`) — 2026-11-30

Exécution du protocole figé (données neuves, indices 13000–13099) : 1800 cas, 1319 identifiés et acceptés par la porte (366 avec erreurs-types locales), 0 plantage. Données : `donnees-recourse/w8v2-incertitude-integrateur.jsonl.gz`.

## Verdict : U2′ (intervalle de profil à 99 %) ADOPTÉE — critères V1, V2, V3 satisfaits sans modification
| Critère | Résultat | Seuil | |
|---|---|---|---|
| **V1** couverture du retard vrai (I1), intervalle à 99 % | 796/807 = 98.6 % [97.6 ; 99.3] (SNR 20 / 50 / 200 : 98.1 / 99.2 / 98.6 %) | borne inf. ≥ 92 % | satisfait |
| **V2** inaptes parmi les recommandations de U2′ (I1 + I2) | 5/1319 = 0.4 % [0.1 ; 0.9] | borne sup. ≤ 1 % | satisfait |
| **V3** recommandations sûres U2′ / U0 | 1314 / 1212 = 1.084 | ≥ 0,80 | satisfait |

Comparaison sur les mêmes essais :
| Politique | Inaptes parmi les recommandations | SNR 20 / 50 / 200 | Recommandations sûres |
|---|---|---|---|
| U0 actuelle | 107/1319 = 8.1 % [6.7 ; 9.7] | 18.0 / 3.7 / 0.0 % | 1212 |
| U1 refus sans incertitude | 0/366 = 0.0 % [0.0 ; 1.0] | (refus à SNR 20 et 50) | 366 (ratio 0.30) |
| U2 profil à 95 % | 13/1319 = 1.0 % [0.5 ; 1.7] | 2.6 / 0.0 / 0.0 % | 1306 |
| **U2′ profil à 99 %** | 5/1319 = 0.4 % [0.1 ; 0.9] | 1.0 / 0.0 / 0.0 % | 1314 |

À 95 % la politique répète l'échec de la v1 (couverture 93.7 % ; inaptes 13/1319 = 1.0 % [0.5 ; 1.7]) : l'écart de calibration est donc réel et le niveau 99 % le corrige sans perte de recommandations sûres (+8.4 % par rapport à U0).

## Intégration
`integrator.identify` 1.3.0 publie `uncertainty` (intervalle de profil à 99 % du retard, ligne de base ajustée ; forme fermée vérifiée contre les moindres carrés pondérés directs à 1e-13) ; le réglage guidé de l'intégrateur (`PythonDiagnostics.RecommendTuningAsync`) en tire les erreurs-types équivalentes. Aucun changement du réglage lui-même.

## Limites
Synthétique ; bruit blanc (le profil suppose des résidus blancs : l'avertissement `correlated_residuals` reste bloquant) ; **le défaut équivalent de la famille IPDT reste à traiter** (12/151 inaptes en F2) ; aucune donnée réelle ; le niveau 99 % est dérivé d'un écart de calibration observé en v1 (pas de seuil ajusté aux critères de sécurité, qui sont restés identiques).
