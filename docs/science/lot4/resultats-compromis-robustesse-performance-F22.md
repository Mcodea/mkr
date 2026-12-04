# Résultats — compromis robustesse / performance de D1 (F22) — 2026-12-04

Protocole `protocole-compromis-robustesse-performance-F22.md` (figé avant le script `recourse/analyze_f22.py`) ; chiffres : `resultats-compromis-robustesse-performance-F22.json` ; données : `donnees-recourse/f21.jsonl.gz` (aucun nouveau calcul de chaîne). Mesures **descriptives**, sans critère d'adoption.

| Mesure | n | médiane | P10 | P90 | max | part > ×2 | part > ×5 | D1 plus rapide |
|---|---|---|---|---|---|---|---|---|
| M1 IAE(P1)/IAE(P0), tous cas appariés stables | 2 666 | **×1,66** | ×1,40 | ×2,26 | ×4,0 | 18,6 % | 0 % | **0 %** |
| M2 P0 sûr (Ms vrai ≤ 2) | 2 629 | ×1,66 | ×1,40 | ×2,22 | ×4,0 | 18,1 % | 0 % | 0 % |
| M2 P0 inapte (Ms vrai > 2) | 37 | ×2,15 | ×1,19 | ×2,39 | ×2,8 | 54,1 % | 0 % | 0 % |

- Le prix de D1 est **toujours un ralentissement** (aucun cas où D1 est plus rapide) et reste **borné** (max ×4,0 ; aucun cas > ×5) sur l'IAE d'un échelon de consigne.
- Le prix dépend du SNR et de la longueur d'essai, c'est-à-dire de l'étendue de l'ensemble de modèles : médiane ×1,4–1,9 à SNR 50, jusqu'à **×2,53 pour I1, L = 8, SNR 20** (91 % des cas > ×2) et ×2,06 pour I1/L5/SNR20 (strates complètes dans le JSON).
- Lecture : D1 paie la robustesse là où l'incertitude de structure est réelle ; là où P0 était déjà sûr, le surcoût médian est modéré (×1,66) mais non nul. Le temps de réponse nominal de P1 (médiane 67 s, P10–P90 7–606 s) n'est qu'informatif (échelle des procédés simulés).
- **Décision préalable du protocole** : médiane globale ≤ ×2 mais ≥ ×2 dans deux strates SNR 20 (I1/L5, I1/L8) où P0 était sûr ⇒ **piste de réduction à étudier par un protocole distinct sur données neuves** (par exemple prudence proportionnée à l'étendue de l'ensemble de modèles) ; aucune modification du moteur à partir de F22. D1 reste le défaut.
- À afficher à l'utilisateur en termes simples (notice/guide) : « réglage prudent : réponse typiquement 1,7 fois plus lente qu'un réglage nominal, jusqu'à 4 fois dans le pire cas observé ».

Limites : IAE d'échelon de consigne seulement (ni rejet de perturbation, ni bruit de mesure, ni effort de commande) ; synthétique, I1/I2, SNR 20/50, bruit blanc ; ≠ qualification industrielle.
