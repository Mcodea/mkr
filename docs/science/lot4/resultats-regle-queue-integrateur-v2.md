# Résultats — règle de queue de l'intégrateur, candidate R3 (W3 v2, protocole `protocole-regle-queue-integrateur-v2.md`) — 2026-11-30

Exécution du protocole figé (commit `082b1e9` pour le code, protocole et données neuves antérieurs : indices 8100–8199) : 56,700 essais synthétiques, 0 plantage, 401 illisibles (comptés « non admis »). Données : `donnees-recourse/w3v2-regle-queue.jsonl.gz` ; chiffres : `resultats-regle-queue-integrateur-v2.json`.

## Verdict : R3 ADOPTÉE (T1′–T5′ et T7 satisfaits)
| Critère | Résultat | Seuil | |
|---|---|---|---|
| T1′ fausse admission (autorégulants établis, blanc, L≥5, SNR≥20) | 0/3000 = 0.0 % [0.0 ; 0.1] | borne sup. ≤ 1 % | satisfait |
| T2′ détection I1 (intégrateur pur) | 396/400 = 99.0 % [97.5 ; 99.7] | borne inf. ≥ 90 % | satisfait |
| T2′ détection I2 (avec inertie) | 394/400 = 98.5 % [96.8 ; 99.4] | borne inf. ≥ 90 % | satisfait |
| T3′ fausse admission, AR(1) φ = 0,9 | 0/3000 = 0.0 % [0.0 ; 0.1] | borne sup. ≤ 1 % | satisfait |
| T4′ détection R3 − R0 | +49.2 points [+45.9 ; +52.6] | borne inf. ≥ −1 point | satisfait |
| T5′ fausse admission R3 − R0 | +0.0 points [+0.0 ; +0.0] | borne sup. ≤ +1 point | satisfait |
| T7 autorégulants non établis R3 − R0 | -7.2 points [-10.0 ; -4.6] (R3 : 0/391 = 0.0 % [0.0 ; 0.9] ; R0 : 28/391 = 7.2 % [4.8 ; 10.2]) | borne sup. ≤ +1 point | satisfait |

## Observations
- Détection sous bruit corrélé (φ = 0,9, L≥5, SNR≥50) : R3 I1 366/400 = 91.5 % [88.3 ; 94.0], I2 386/400 = 96.5 % [94.2 ; 98.1] ; R0 263/400 = 65.8 % [60.9 ; 70.4] / 282/400 = 70.5 % [65.8 ; 74.9] ; R2 (orientation v2, MCO) 135/400 = 33.8 % [29.1 ; 38.6] / 114/400 = 28.5 % [24.1 ; 33.2]. L'erreur-type robuste est la différence décisive.
- Les perturbations « confondues » (dérive 5 %, échelon de charge) ne sont **jamais** admises par R3 (0/13500 = 0.0 % [0.0 ; 0.0] ; 0/13500 = 0.0 % [0.0 ; 0.0]) alors que R2 en admet 8,8 % et 10,5 % et R0 0,9 % et 2,9 % : R3 refuse plus qu'il n'accepte quand la preuve manque (la distinction « absence de preuve » est traitée dans W4).
- **R2 (critère d'intégrateur de l'orientation v2) échoue en sécurité** : 144/3000 = 4.8 % [4.1 ; 5.6] de fausses admissions sous bruit corrélé, 39/391 = 10.0 % [7.2 ; 13.4] sur les autorégulants non établis. À reprendre dans W6 (orientation non bloquante) avec le test de R3.
- La garde numérique ajoutée dans `tail_test` avant intégration (pente finale > 1e-9 de la pente moyenne, pour les données sans bruit) a été vérifiée sans effet : 0 différence sur 3 000 cas tirés au hasard.

## Intégration (moteur 1.2.0)
`integrator.identify` refuse (`fit_integrator_tail`) si l'essai d'estimation n'est pas `admissible` selon R3 ; la règle R0 (variation de queue > 4 × tolérance) n'est conservée que comme avertissement `integrator_tail_below_tolerance` ; l'essai de validation produit `integrator_validation_tail` selon R3. Le refus distingue encore mal « incompatible » et « données insuffisantes » : traité dans W4.

## Limites
Synthétique ; bruit gaussien AR(1) ; les seuls autorégulants non établis testés sont ceux du générateur ; l'inflexion d'un autorégulant d'ordre ≥ 2 (accélération) n'a donné aucune fausse admission mais n'est pas prouvée impossible ; aucune donnée réelle (W7). Une réussite synthétique n'est pas une qualification industrielle.
