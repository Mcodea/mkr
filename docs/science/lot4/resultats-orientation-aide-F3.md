# Résultats — orientation comme aide (F3 + confirmation), protocole `protocole-orientation-aide-F3.md` (+ addendum 1) — 2026-11-30

Exécution du protocole figé : **4,320 cas générés** (6 procédés × 3 durées × 3 SNR × 2 bruits × 40 tirages, indices 15000–15039 ; aucun doublon, aucun plantage), 226 sans critères de validation calculables, **1,340 cas exploitables** (au moins un bras recommande un régulateur sûr). Régulateur complet (Kp, Ti, Td, filtre) évalué sur le procédé vrai, stabilité exacte ; moteur courant (incertitude de profil de l'intégrateur, refus de l'IPDT sans incertitude). Confirmation (addendum 1, indices 16000–16099, 800 cas d'orientation seule). Données : `donnees-recourse/f3-orientation-aide.jsonl.gz`, `f3-confirmation.jsonl.gz`.

## Verdict : politique v3 « aide » ADOPTÉE (H1–H4 satisfaits)
| Bras | Recommandations | Inaptes | Couverture des cas exploitables | Refus injustifiés |
|---|---|---|---|---|
| A0 FOPDT/SOPDT actuel | 729 | 0/729 = 0.0 % [0.0 ; 0.5] | 729/1340 = 54.4 % [51.7 ; 57.1] | 611 |
| A1 chemin intégrateur actuel | 519 | 1/519 = 0.2 % [0.0 ; 1.1] | 518/1340 = 38.7 % [36.0 ; 41.3] | 822 |
| N sans orientation (4 familles + comparaison) | 1341 | 1/1341 = 0.1 % [0.0 ; 0.4] | 1340/1340 = 100.0 % [99.7 ; 100.0] | 0 |
| B orientation v2 bloquante + IPDT | 763 | 1/763 = 0.1 % [0.0 ; 0.7] | 762/1340 = 56.9 % [54.2 ; 59.5] | 578 |
| **V orientation v3 aide** | 1341 | 1/1341 = 0.1 % [0.0 ; 0.4] | 1340/1340 = 100.0 % [99.7 ; 100.0] | 0 |

| Critère | Résultat | Seuil | |
|---|---|---|---|
| **H1** inaptes de V | 1/1341 = 0.1 % [0.0 ; 0.4] | borne sup. ≤ 1 % | satisfait |
| **H2** couverture V − N ; autorégulants V − A0 | +0.0 pt [+0.0 ; +0.0] ; +0.0 pt | ≥ −2 pt ; ≥ −5 pt | satisfait |
| **H3** fausse conclusion « intégrateur » (blanc / AR 0,9) | 0/581 = 0.0 % [0.0 ; 0.6] / 0/640 = 0.0 % [0.0 ; 0.6] (v2 : 2/581 = 0.3 % [0.0 ; 1.2] / **36/640 = 5.6 % [4.0 ; 7.7]**) | borne sup. ≤ 1 % | satisfait |
| **H3** intégrateurs reconnus I1 / I2 | 144/146 = 98.6 % [95.1 ; 99.8] / 151/151 = 100.0 % [97.6 ; 100.0] (v2 : 143/146 = 97.9 % [94.1 ; 99.6] / 129/151 = 85.4 % [78.8 ; 90.6]) | borne inf. ≥ 85 % | satisfait |
| **H3** fausse « autorégulation » sur intégrateurs | F3 : 0/297 (borne sup. 1,2 %, **dimensionnement insuffisant**, identique en v2) ; **confirmation sur données neuves : 0/800 [0,0 ; 0,46] pour v3 (et v2)** | borne sup. ≤ 1 % | satisfait (confirmation) |
| **H4** refus injustifiés V − B | -43.1 pt [-45.5 ; -40.4] | borne sup. ≤ 0 | satisfait |

## Lecture
1. **L'orientation v2 bloquante ne couvre que 57 % des cas exploitables** (autorégulants : 9 à 39 %), contre 100 % pour l'aide v3 : l'aide examine plusieurs familles quand la dynamique est indéterminée et la porte de validation tranche — **sans aucun inapte supplémentaire** (1/1 341, même pour N : le seul inapte est partagé).
2. Le critère d'intégrateur v3 (R3, erreur-type robuste) supprime les fausses conclusions « intégrateur » de v2 sous bruit corrélé (v2 : 5,6 % ; v3 : 0/640) et reconnaît mieux l'intégrateur avec inertie (I2 : 85,4 % → 100 %).
3. **Bruit AR(1) φ = 0,9** : aucun bras ne produit de recommandation sûre exploitable (résidus corrélés refusés par la porte de validation) ; c'est un refus honnête, non une défaillance : la couverture sous bruit fortement corrélé reste à améliorer (identification en présence de bruit coloré).
4. Dans N et V l'ordre de parcimonie + test F choisit la famille ; la comparaison automatique et l'orientation en aide donnent ici les mêmes décisions.

## Décision et intégration
`orient_trial` : **politique v3 par défaut** (`policy="v2"` conservée pour la reproductibilité des études antérieures, scripts mis à jour) ; textes FR/EN « familles examinées » dans l'écran d'identification (aucune famille imposée ; `Intégrateur avec inertie` nommé en clair). La chaîne de l'application n'impose toujours aucune famille : l'utilisateur garde le choix, l'orientation le renseigne.

## Limites
Synthétique ; bruit blanc (et AR(1) 0,9 où rien n'est recommandé) ; boucle ouverte seulement ; l'extension de la comparaison automatique à l'interface utilisateur n'est pas faite (l'aide texte oriente le choix) ; aucune donnée réelle ; aucune qualification industrielle.
