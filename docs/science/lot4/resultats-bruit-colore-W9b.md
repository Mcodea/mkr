# Résultats — bruit coloré, itération 2 (W9b, protocole `protocole-bruit-colore-W9b.md`) — 2026-11-30

Exécution du protocole figé (données neuves, indices 18000–18029) : **4,320 cas** (aucun doublon, aucun plantage), 2,666 exploitables. Données : `donnees-recourse/w9b-bruit-colore.jsonl.gz`.

## Verdict : G1E ADOPTÉ (K1′, K2′, K3′ satisfaits)
| Critère | Résultat | Seuil | |
|---|---|---|---|
| **K1′** inaptes parmi les recommandations de G1E, tous cas | 2/2532 = 0.1 % [0.0 ; 0.3] | borne sup. ≤ 1 % | satisfait |
| **K1′** idem, cas AR(1) seuls | 2/1444 = 0.1 % [0.0 ; 0.5] | borne sup. ≤ 1 % | satisfait |
| **K2′** bruit blanc, palier 100 : inaptes G1E − G0 ; couverture G1E − G0 | +0.0 pt [+0.0 ; +0.0] ; +5.6 pt [+3.7 ; +7.6] | ≤ +0,5 pt ; ≥ −1 pt | satisfait |
| **K3′** couverture sous AR(1), palier 100 : G1E − G0 | +90.5 pt [+88.7 ; +92.4] | borne inf. ≥ +10 pt | satisfait |

Comparaison des trois bras (inaptes parmi les recommandations) : G0 0/997 = 0.0 % [0.0 ; 0.4] ; G1 17/2571 = 0.7 % [0.4 ; 1.1] (AR : 17/1481 = 1.1 % [0.7 ; 1.8]) ; **G1E 2/2532 = 0.1 % [0.0 ; 0.3]**. Part des recommandations avec incertitude quantifiée : G0 88 %, G1 56 %, **G1E 90 %**.

Couverture des cas exploitables :
| Bruit | Palier | G0 actuel | G1 | G1E |
|---|---|---|---|---|
| white | 20 | 488/550 = 88.7 % [85.8 ; 91.2] | 550/550 = 100.0 % [99.3 ; 100.0] | 549/550 = 99.8 % [99.0 ; 100.0] |
| white | 100 | 509/540 = 94.3 % [92.0 ; 96.1] | 540/540 = 100.0 % [99.3 ; 100.0] | 539/540 = 99.8 % [99.0 ; 100.0] |
| ar05 | 20 | 0/555 = 0.0 % [0.0 ; 0.7] | 518/555 = 93.3 % [90.9 ; 95.3] | 517/555 = 93.2 % [90.7 ; 95.1] |
| ar05 | 100 | 0/566 = 0.0 % [0.0 ; 0.6] | 529/566 = 93.5 % [91.1 ; 95.4] | 514/566 = 90.8 % [88.1 ; 93.1] |
| ar09 | 20 | 0/112 = 0.0 % [0.0 ; 3.2] | 103/112 = 92.0 % [85.3 ; 96.3] | 102/112 = 91.1 % [84.2 ; 95.6] |
| ar09 | 100 | 0/343 = 0.0 % [0.0 ; 1.1] | 314/343 = 91.5 % [88.1 ; 94.3] | 309/343 = 90.1 % [86.4 ; 93.0] |

## Lecture
1. **La correction d'autocorrélation supprime le risque que W9 avait révélé** : les 17 inaptes de G1 (0,7 %, AR : 1,1 %) deviennent 2 (0,1 %) et l'incertitude est quantifiée pour 90 % des recommandations (56 % pour G1) ; le coût en couverture est négligeable (-0.9 pt [-2.0 ; +0.3]).
2. Sous bruit AR(1), la couverture passe de **0 % à environ 91–93 %** ; sous bruit blanc, elle passe de 89–94 % à 99,8 % (la porte historique refusait aussi des modèles corrects par fausse alarme de corrélation).
3. Aucune fuite de régression mesurée sur les cas blancs (inaptes 0/1 088).
## Intégration (moteur)
- `validation_gate.NOISE_AWARE_RESIDUALS = True` : `assess_model`, `compare_models`, `compare_families` calculent le profil de bruit des paliers (≥ 40 points) et ne refusent « résidus » que si la corrélation des résidus dépasse significativement celle du bruit ; palier trop court → critère historique.
- `fopdt.COLORED_NOISE_POLICY = "effective_dof"` : erreurs-types (FOPDT, SOPDT, IPDT, intégrateur) publiées malgré `correlated_residuals`, inflées de √(n/n_eff) ; intervalle de profil de l'intégrateur élargi de même.
- Reproductibilité : `engine/legacy_policies.py` (`use_historical()`, `historical()`) ; les exécuteurs des études antérieures et le banc `evaluate.py` l'utilisent.
- Tests modifiés **parce que le comportement adopté a changé** (jamais pour faire passer la CI) : `test_scenario_pipeline` (le constat historique reste testé sous politique historique ; sous politique adoptée le FOPDT reste refusé et le SOPDT est accepté : 0,141 en échelle de Fisher contre un seuil de 0,149) ; `test_fopdt` (historique : erreurs-types non publiées ; adopté : publiées et inflées d'exactement √((1+ρ)/(1−ρ))).
## Limites
Synthétique ; bruit gaussien AR(1) ; Fisher-z et n_eff d'un AR(1) approximatifs ; bruit de perturbation propre à la phase de réponse non couvert ; **aucune donnée réelle** ; le seuil d'acceptation du SOPDT du scénario LOT 9 est un cas limite (0,141 contre 0,149) : à confirmer sur des données réelles.
