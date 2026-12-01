# Résultats — validité de la règle de la moitié pour l'intégrateur avec inertie (protocole `protocole-regle-de-la-moitie-IPDT.md`) — 2026-12-01

Exécution du protocole figé (déterministe, θ = 1 s, h = 0,1 s, objectif « balanced » Ms ≤ 1,7, stabilité exacte). Données : `resultats-regle-de-la-moitie-IPDT.json`.

## Verdict : la structure actuelle (A) est CONSERVÉE — aucune alternative ne la domine strictement sur la grille
| τ/θ | A (règle actuelle) : structure, IAE charge, gain de bruit | B (toujours PID) | C (toujours réduit) |
|---|---|---|---|
| 0,05 | PI · 21,7 · 0,44 | PID · 21,2 · 0,62 | = A |
| 0,1 | PI · 22,1 · 0,44 | PID · 21,2 · 0,95 | = A |
| 0,2 | PI · 29,5 · 0,38 | PID · 21,2 · 1,63 | = A |
| 0,5 | PI · 42,4 · 0,31 | PID · 21,2 · 2,97 | = A |
| 1 | PI · 63,8 · 0,25 | PID · 27,3 · 3,49 | = A |
| 2 | PID · 27,3 · 4,31 | = A | PI · 104,3 · 0,20 |
| 5 | PID · 36,1 · 4,83 | = A | PI · 362,4 · 0,11 |
| 10 | PID · 48,9 · 5,19 | = A | PI · 945,7 · 0,07 |
| 20 | PID · 67,4 · 5,80 | = A | PI · 3 425,7 · 0,03 |

## Lecture
1. **Critère figé satisfait** : pour chaque τ/θ, ni B ni C n'ont à la fois une IAE de charge plus faible **et** un gain de bruit inférieur ou égal ; la règle de la moitié n'est dominée nulle part (domination : aucune).
2. **Pour τ > θ la réduction est fortement pénalisante** (C : IAE de charge ×3,8 à τ/θ = 2, ×51 à τ/θ = 20) : le PID série à τ_D = τ est justifié par la mesure.
3. **Pour τ ≤ θ, la règle choisit le PI plus lent et peu bruité ; ce n'est pas la seule solution raisonnable** : le PID (B) obtient une IAE de charge jusqu'à 2,3 fois plus faible (τ/θ = 1 : 27,3 contre 63,8) mais avec un gain de bruit jusqu'à 14 fois plus élevé (τ/θ = 1 : 3,49 contre 0,25). C'est un **compromis** (front de Pareto), pas une domination : la règle de Skogestad (simplicité, peu de bruit sur la commande) est conservée par défaut ; **à proposer comme alternative** dans la liste du réglage guidé lorsque la commande peut absorber le bruit (piste, sans changement d'interface par défaut).
## Limites
Modèle exact (aucune incertitude d'identification) ; sans saturation ; deux grandeurs seulement ; aucune donnée réelle.
