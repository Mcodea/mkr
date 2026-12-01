# Résultats — tolérance de modèle déclarée par l'utilisateur (F5, protocole `protocole-tolerance-declaree-F5.md`) — 2026-12-01

Exécution du protocole figé (indices 20000–20099 ; P1 de contrôle et P5 ; 1 800 cas, aucun doublon, aucun plantage, 199 sans critères de validation calculables). Données : `donnees-recourse/f5-tolerance-declaree.jsonl.gz`.

## Verdict : le mécanisme est **adoptable pour une variation déclarée de 30 %** (S1–S3 satisfaits) ; **pas de branchement par défaut ni dans l'interface sans autorisation**
| Bras | Recommandations | Inaptes parmi elles (P1 + P5) | Couverture P1 (linéaire) | Couverture P5 faible (|κ| ≤ 0,23) | Couverture P5 (tous κ) |
|---|---|---|---|---|---|
| D0 aucune déclaration (chaîne actuelle) | 655 | 0/655 = 0.0 % [0.0 ; 0.6] | 655/829 = 79.0 % [76.1 ; 81.7] | 0/268 = 0.0 % [0.0 ; 1.4] | 0/772 = 0.0 % [0.0 ; 0.5] |
| D10 variation déclarée 10 % | 662 | 0/662 = 0.0 % [0.0 ; 0.6] | 662/829 = 79.9 % [77.0 ; 82.5] | 0/268 = 0.0 % [0.0 ; 1.4] | 0/772 = 0.0 % [0.0 ; 0.5] |
| D20 variation déclarée 20 % | 701 | 0/701 = 0.0 % [0.0 ; 0.5] | 662/829 = 79.9 % [77.0 ; 82.5] | 39/268 = 14.6 % [10.6 ; 19.4] | 39/772 = 5.1 % [3.6 ; 6.8] |
| **D30 variation déclarée 30 %** | 796 | 1/796 = 0.1 % [0.0 ; 0.7] | 662/829 = 79.9 % [77.0 ; 82.5] | 124/268 = 46.3 % [40.2 ; 52.4] | 133/772 = 17.2 % [14.6 ; 20.1] |

| ν | S1 sécurité (borne sup. ≤ 1 %) | S2 couverture P5 faible vs D0 (≥ +20 pt) | S3 non-régression P1 (couverture ≥ −1 pt ; inaptes ≤ +0,5 pt) | Mécanisme |
|---|---|---|---|---|
| D10 | oui | +0.0 pt [+0.0 ; +0.0] (non) | +0.8 pt [+0.2 ; +1.6] ; inaptes +0.0 pt [+0.0 ; +0.0] (oui) | **non** |
| D20 | oui | +14.6 pt [+10.1 ; +19.0] (non) | +0.8 pt [+0.2 ; +1.6] ; inaptes +0.0 pt [+0.0 ; +0.0] (oui) | **non** |
| D30 | oui | +46.3 pt [+40.3 ; +52.2] (oui) | +0.8 pt [+0.2 ; +1.6] ; inaptes +0.0 pt [+0.0 ; +0.0] (oui) | **adoptable** |

## Lecture
1. **Sécurité conservée** : 0 inapte parmi 662–701 recommandations pour D10 et D20, **1/796 (0,1 %, borne supérieure 0,7 %) pour D30** ; l'unique inapte est un P5 de |κ| entre 0,23 et 0,37 (déclaration de 30 % trop optimiste pour ce procédé), recommandé avec les coins à ± 30 % — mesuré, non masqué. Pour |κ| ≥ 0,37 la porte refuse toujours (erreur de validation supérieure à 30 % de la réponse).
2. **Bénéfice** : couverture des non-linéarités faibles (|κ| ≤ 0,23) de 0 % (D0) à 14,6 % (D20) puis **46,3 % (D30)** ; tous P5 : 0 → 5,1 → **17,2 %**. Les déclarations de 10 % et 20 % sont trop proches de l'erreur réelle (environ 10–30 % de la réponse de validation pour un essai de signe opposé) et laissent la porte refuser.
3. **Non-régression** : couverture du procédé linéaire +0,8 point (79,0 → 79,9 %), aucun inapte supplémentaire (la couverture de P1 n'atteint pas 100 % dans aucun bras : essais courts et bruités, refus légitimes).
## Décision
- **Moteur** : `validation_gate.reasons(..., variation)` et `compare_families` (clé optionnelle `variation`) restent disponibles, **défaut inchangé** ; D30 satisfait les critères figés.
- **Interface** : brancher le mécanisme exige une **nouvelle saisie** de la « variation attendue du procédé (%) » avant l'estimation (aujourd'hui demandée au réglage seulement) : modification d'un écran validé → **autorisation de l'utilisateur requise**. Sans autorisation, le moteur reste inchangé par défaut.
- **Limites** : synthétique ; une seule non-linéarité statique ; la variation déclarée est une préférence : D30 fonctionne ici parce que la non-linéarité reste inférieure à ~30 % de la réponse ; un procédé plus non linéaire est refusé ; aucune donnée réelle ; ν > 30 % non étudié.
