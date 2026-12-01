# Résultats — robustesse de la chaîne par défaut à une non-linéarité de Hammerstein (F4, protocole `protocole-non-linearite-F4.md`) — 2026-12-01

Exécution du protocole figé : 900 cas (P5, κ ∈ ±[0,1 ; 0,5], L ∈ {3, 5, 8}, SNR ∈ {20, 50, 200}, indices 19000–19099 ; aucun doublon, aucun plantage), 129 sans critères de validation calculables (refus d'entrée), **771 évaluables**. Données : `donnees-recourse/f4-non-linearite.jsonl.gz`.

## Constat : la chaîne par défaut **ne recommande rien** sur ce procédé (771 abstentions sur 771)
| | Cas | Recommandations | Inaptes |
|---|---|---|---|
| |κ| 0,10–0,23 | 251 | 0 | 0 |
| |κ| 0,23–0,37 | 283 | 0 | 0 |
| |κ| 0,37–0,50 | 237 | 0 | 0 |
Même pour les non-linéarités faibles (|κ| < 0,15, soit environ 10 % d'asymétrie de gain entre l'échelon d'estimation et l'échelon de validation de signe opposé) : 100 cas sur 100 refusés. Causes systématiques : `validation_rmse` et `validation_residuals` (l'essai de validation de signe et d'amplitude différents expose l'erreur de structure), souvent accompagnés de `parameter_bound`, `fast_pole_resolution` ou `short_horizon`. L'orientation est « indéterminée » dans 509 cas et « autorégulant » dans 262.

## Verdict sur les critères figés
- **N1** (inaptes parmi les recommandations, borne supérieure ≤ 1 %) : **non évaluable** — aucune recommandation. La sécurité est assurée **par le refus**, pas par la qualité d'un modèle : aucune affirmation de robustesse du réglage à la non-linéarité n'est possible ici.
- **N2** : voir le tableau (refus 100 % dans chaque tercile).
Décision figée : N1 non satisfait (non évaluable) → une étude sur la manière de traiter la non-linéarité est justifiée ; elle n'est **pas** une étude de « détection » : la porte la détecte déjà (par l'essai de validation de signe opposé). Le défaut est **la couverture** : un procédé légèrement non linéaire — c'est-à-dire presque tout procédé réel — est refusé parce que le critère de RMSE (≈ 2 écarts-types du bruit de palier) exige un modèle qui explique les données au niveau du bruit.

## Suite (nouveau protocole, nouvelles données)
**F5 — tolérance de modèle déclarée** : relier le critère d'adéquation à une préférence simple de l'utilisateur (la variation attendue du procédé, déjà demandée par le réglage guidé) : le modèle est accepté si l'erreur de validation, convertie en incertitude multiplicative, laisse un réglage qui respecte l'objectif de robustesse sur l'ensemble d'incertitude correspondant (aptitude à la régulation, cf. ADR 0011 et W8) ; mesurer sécurité (stabilité exacte, Ms vrai sur le procédé linéarisé et simulation non linéaire) et couverture sur P5 et P1 de contrôle.
## Limites
Synthétique ; une seule non-linéarité statique quadratique ; vérité par linéarisation au point de fonctionnement de l'essai (le gain incrémental K(1 + 2κ) peut s'annuler pour κ = −0,5) ; aucune donnée réelle.
