# Résultats — réglage de l'IPDT sans incertitude quantifiée (W8-IPDT, protocole `protocole-incertitude-ipdt.md`) — 2026-11-30

Exécution du protocole figé : 900 cas (I2 × 3 durées × 3 SNR × 100 tirages, indices 14000–14099), 689 identifiés et acceptés par la porte, dont 531 avec erreurs-types publiées ; 0 plantage. Données : `donnees-recourse/w8ipdt-incertitude-ipdt.jsonl.gz`.

## Verdict : P1 (refus sans incertitude quantifiée) ADOPTÉE — I1 et I2 satisfaits
| Politique | Inaptes parmi les recommandations | SNR 20 / 50 / 200 | Recommandations sûres |
|---|---|---|---|
| P0 actuelle | 134/567 = 23.6 % [20.2 ; 27.4] | 52.9 / 25.5 / 1.4 % | 433 |
| **P1 refus sans incertitude** | **0/409 = 0.0 % [0.0 ; 0.9]** (borne sup. ≤ 1 % : satisfait) | 0 / 0 / 0 % | 409 (ratio 0.945 ≥ 0,80 : satisfait) |

L'identification IPDT est privée d'erreurs-types dans 91/211 cas à SNR 20, 57/240 à SNR 50 et 10/238 à SNR 200 ; P0 recommandait tout de même, sur le modèle nominal : **23,6 % d'inaptes (52,9 % à SNR 20)**. Aucune recommandation sûre n'est perdue de manière significative (−5,5 %).

## Intégration
`recommend_ipdt.calculate` refuse (`uncertainty_not_quantified`, avec actions : essai plus long ou moins bruité, ou variation du procédé déclarée) lorsque ni erreurs-types ni variation déclarée ne sont fournies ; texte FR/EN dans le réglage guidé. Une variation déclarée (en pourcentage) rend le réglage de nouveau possible.

## Limites
Synthétique ; bruit blanc ; vérité I2 seule ; la politique refuse au lieu de fournir une incertitude quand elle manque (un intervalle de profil à trois paramètres non linéaires pourrait réduire les refus : protocole distinct si le coût en refus s'avère gênant : 22 % des essais IPDT à SNR 50, 43 % à SNR 20).
