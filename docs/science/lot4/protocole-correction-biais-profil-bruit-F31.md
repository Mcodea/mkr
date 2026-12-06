# Protocole pré-enregistré — correction du biais du profil de bruit automatique en bruit coloré (F31) — v1.0, 2026-12-06, AVANT le code du candidat et l'exécution

## Contexte et mécanisme
F30 (`resultats-motifs-abstention-residuels-F30.md`) : en AR(1) 0,9, 68,4 % d'abstentions sous la porte 1.2.0 ; aucun motif n'est seul bloquant à plus de 50 % (`validation_residuals` 44,8 %). **Observation exploratoire** : le profil de bruit automatique (`validation_gate.noise_profile`) estime l'autocorrélation de rang 1 du bruit à une médiane de 0,69 pour un vrai coefficient de 0,9.

Mécanisme (vérifié par lecture du code) : l'estimateur est `Σ(x_k − m)(x_{k+1} − m) / Σ(x_k − m)²` calculé **par palier d'avant l'échelon** (moyenne m retranchée par palier), puis sommé sur les deux essais (≈ 20 points par palier, 40 au total). Son espérance est biaisée à la baisse : **E[r₁] ≈ ρ − (1 + 3ρ)/n** pour une série AR(1) de longueur n (Kendall 1954 ; Marriott & Pope 1954, *Biometrika* 41 ; Box, Jenkins & Reinsel §2.1.6). Pour n = 20 et ρ = 0,9 : biais ≈ −0,19, soit 0,71, en accord avec la médiane observée (0,69). La porte compare donc l'autocorrélation des résidus à un bruit **sous-estimé**, ce qui la rend plus sévère que nécessaire en bruit coloré.

## Candidat
**K1 (Marriott–Pope)** : inversion de l'espérance ci-dessus, `ρ̃ = (r̂ + 1/n_p) / (1 − 3/n_p)`, avec n_p = nombre moyen de points par palier (n_total/2), borné à [−0,999 ; 0,999]. À ρ = 0 elle ne corrige que le biais −1/n_p. **K0** = estimateur actuel (référence, inchangé). Option moteur `validation_gate.NOISE_AUTOCORRELATION` (`"raw"` par défaut = K0 ; `"marriott_pope"` = K1), **non adoptée** tant que ce protocole n'a pas conclu. Aucun seuil, aucune variance, aucune chaîne n'est modifié.

## Plan
- Cellules : I1/I2 × SNR {20, 50, 200} × L {2, 3, 5, 8}, **indices neufs 92000–92099** (100 par cellule, **2 400 cas**), bruit blanc ET AR(1) 0,9 sur la même plante (bancs de F26, politiques adoptées de F28).
- Deux campagnes **sur les mêmes clés** : **F31a** (K0) et **F31b** (K1), comparées cas par cas (appariées).
- Banc : `run_f31a.py` / `run_f31b.py` (clone de `run_f30.py` ; l'option du candidat est fixée et enregistrée dans chaque ligne), analyse `analyze_f31.py` (deux fichiers).

## Critères d'adoption (figés ; Clopper–Pearson 95 %)
- **K-C (couverture, AR(1))** : taux de recommandations émises (P0) en AR(1) avec K1 ≥ taux K0 **+ 10 points** (gain minimal pour justifier un changement de la porte), IC publié.
- **K-S1 (sécurité, AR(1))** : parmi les recommandations **robustes P1** émises avec K1 en AR(1), **0 inapte et borne supérieure de Clopper–Pearson ≤ 1 %** (exige n ≥ 367). Même critère reporté pour P0 (information).
- **K-S2 (sécurité, bruit blanc)** : idem en bruit blanc avec K1 (n ≥ 367, 0 inapte pour P1-robuste).
- **K-S3 (cas nouvellement acceptés)** : parmi les cas acceptés par K1 et refusés par K0 (en AR(1) et en blanc), nombre d'inaptes P1-robuste avec borne publiés ; **tout inapte** dans cet ensemble est publié nominativement.
- **K-N (non-régression K0)** : toute recommandation émise par K0 l'est aussi par K1 sauf changement justifié ; les cas perdus sont comptés et publiés.
- **Adoption** : K-C ET K-S1 ET K-S2 satisfaits. Sinon K1 n'est pas adopté (rejet publié) ; si la sécurité n'est pas démontrée par manque d'effectif, le candidat reste « absence de preuve », jamais « incompatibilité démontrée ».

## Si K1 est adopté
Intégration (`validation_gate` 1.3.0, option par défaut `marriott_pope`), historique conservé (`legacy_policies` remet `raw`), tests unitaires (valeur manuelle, équivalence à ρ̂ + 1/n_p pour ρ̂ = 0 avec n_p → ∞, simulation de biais), puis **non-régression** F23 (SOPDT) et F25/F28 sous la nouvelle porte (nouveau protocole), avant toute annonce.

## Limites
Synthétique ; AR(1) 0,9 gaussien ; un seul candidat ; plateaux de 20 points fixés par le banc ; l'effet d'un bruit non AR(1) ou non gaussien n'est pas testé ; ≠ qualification industrielle.

## Addendum 1 (2026-12-06, avant l'exécution des campagnes)
Essai de fumée du banc sur 2 cas : pour un `r̂` brut de 0,81, la correction donne 1,013, **bornée à 0,999** ; la variance de Bartlett `1/(1 − ρ²)` devient alors très grande et le test des résidus ne peut presque plus rejeter. Ce comportement est **inhérent au candidat tel que défini** et il est exactement ce que K-S1 à K-S3 doivent éprouver ; aucun autre borne (par exemple un plafond arbitraire de ρ) n'est ajoutée au candidat. L'analyseur publie en plus le **nombre de cas où le profil corrigé atteint la borne 0,999** (`noise_profile_lag_one.K1_at_clamp_0_999`) et les médianes du profil K0 / K1. Critères, effectifs, indices et règle d'adoption **inchangés**. Les critères de sécurité K-S1/K-S2 sont évalués sur les recommandations robustes P1 (comme F25/F28) ; K-C sur les recommandations P0 émises.
