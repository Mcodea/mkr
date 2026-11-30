# Résultats — validité du test de comparaison de modèles sur l'essai de validation (W4-E1, protocole `protocole-test-comparaison-modeles.md`) — 2026-11-30

Exécution du protocole figé (commits antérieurs : protocole, tests `paired_tests`, exécuteur) : 8,100 essais synthétiques (P1 = H0, P2 et P3 = H1 ; 3 durées × 3 SNR × 3 bruits × 100 tirages, indices 9000–9099), 7,762 avec les deux ajustements réussis (338 refus `fit_baseline`, non comptés). Données : `donnees-recourse/w4-tests-appaires.jsonl.gz` ; chiffres : `resultats-test-comparaison-modeles.json`.

## Verdict : le test F actuel est CONSERVÉ
| Test | Taille, bruit blanc | AR(1) 0,5 | AR(1) 0,9 | Puissance (cas matériels, blanc, SNR ≥ 200) |
|---|---|---|---|---|
| F | 0/827 = 0.0 % [0.0 ; 0.4] | 0/855 = 0.0 % [0.0 ; 0.4] | 0/900 = 0.0 % [0.0 ; 0.4] | 641/641 = 100.0 % [99.4 ; 100.0] |
| DM | 1/827 = 0.1 % [0.0 ; 0.7] | 2/855 = 0.2 % [0.0 ; 0.8] | 15/900 = 1.7 % [0.9 ; 2.7] | 594/641 = 92.7 % [90.4 ; 94.6] |
| CW | 1/827 = 0.1 % [0.0 ; 0.7] | 3/855 = 0.4 % [0.1 ; 1.0] | 20/900 = 2.2 % [1.4 ; 3.4] | 576/641 = 89.9 % [87.3 ; 92.1] |

- **K1, K2** : F satisfait le plafond (borne supérieure ≤ 8 %) **y compris sous bruit AR(1) φ = 0,9** (0/900 fausses escalades vers l'ordre 2). Selon la règle de décision figée (« si F satisfait K1 et K2, F est conservé »), **aucun remplacement**.
- Le défaut théorique du test F (indépendance supposée de résidus appariés, emboîtement ignoré) **n'a pas d'effet mesurable sur la fausse escalade** dans ce domaine : l'appariement (corrélation positive des erreurs) rend le test **conservateur** et compense le sur-rejet que l'autocorrélation causerait. À niveau nominal 1 %, F rejette 0 sur 2 582 cas H0 ; DM-HLN 18 et Clark-West 24 (1,7–2,2 % sous φ = 0,9 : légèrement libéraux à forte autocorrélation, la variance de Newey-West sous-estimant la variance de longue période d'un AR(1) persistant à fenêtre ⌊4 (n/100)^(2/9)⌋).
- **Puissance** : F détecte 100 % des cas matériels, DM-HLN 92,7 % (-7.3 points [-9.4 ; -5.5]) et Clark-West 89,9 % (-10.1 points [-12.5 ; -7.8]) : les alternatives perdraient plus de puissance que le plancher figé (−5 points) et ne seraient de toute façon pas retenues (K3 ne s'applique qu'à un candidat quand F échoue K1/K2).
- Information (K4), cas matériels et détections par bruit :

| Bruit | cas matériels (P2/P3, tous SNR) | détectés par F | par DM-HLN | par Clark-West |
|---|---|---|---|---|
| white | 1004 | 1198 | 916 | 920 |
| ar05 | 1109 | 1206 | 904 | 948 |
| ar09 | 1267 | 1162 | 841 | 898 |

## Ce que cette étude ne dit pas
Elle porte sur FOPDT contre SOPDT (modèles emboîtés), bruit gaussien AR(1) et ≤ 500 points ; elle ne valide pas le test F pour **Intégrateur contre FOPDT ou contre IPDT** (modèles non emboîtés ; DM-HLN serait la référence théorique) — à étudier si ces comparaisons doivent être décidées par un test (W5 les mesure bout en bout). Le test F ne contrôle pas non plus la sélection quand les résidus des deux modèles sont dominés par une structure commune (non-linéarité) : l'acceptation par la porte de validation reste le garde-fou.
