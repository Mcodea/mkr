# Résultats — classification de la réponse indicielle (autorégulant / intégrateur / indéterminé), 2026-11-29

Protocole figé avant le code et l'exécution : `protocole-classification-reponse.md` (commit avant `response_class.py`). Module : `engine/response_class.py` 1.0.0 (contrat IPC révision 9, opération `classify_response`), 6 tests. Données **synthétiques** : 7 200 cas (4 familles autorégulantes P1, P2, P3, P6 et 2 intégratrices I1, I2 × durées L = 3, 5, 8 × SNR 20, 50, 200, 1 000 × 100 cas), aucun plantage. **Aucun jeu réel d'échelon net n'est disponible** (S03 : multisinus, S04 : séquence pseudo-aléatoire, S01 : boucle fermée) : la vérification sur données réelles est **non applicable** ; limite déclarée.

## Critères figés
| Critère | Résultat | Seuil | Verdict |
|---|---|---|---|
| S1 spécificité : autorégulant classé « intégrateur » (L ≥ 5) | 18 / 3 200 = **0,56 %**, IC 95 % [0,33 ; 0,89] | borne sup. ≤ 1 % | **satisfait** |
| S2 sensibilité : intégrateur reconnu (L ≥ 5, SNR ≥ 50) | 1 119 / 1 200 = **93,3 %**, IC [91,7 ; 94,6] | borne inf. ≥ 90 % | **satisfait** |
| S4 inversion grave : intégrateur classé « autorégulant » (L ≥ 5) | **0 / 1 600**, borne sup. 0,23 % | ≤ 1 % | **satisfait** |
| S3 part « indéterminé » | rapportée par cellule (ci-dessous) | aucun critère | information |
**Décision : adoptée comme AIDE affichée** (jamais comme sélection automatique ; l'utilisateur garde le choix de la famille).

## Faiblesses publiées (non masquées)
- **Essais courts (L = 3)** : 80 / 1 600 autorégulants (5 %) sont classés « intégrateur » (pente non encore décroissante) et 1 025 / 1 600 restent « indéterminés » ; l'aide ne doit donc **jamais** affirmer « intégrateur » sans rappeler qu'un procédé lent peut paraître intégrateur sur un essai court.
- **Par famille (L ≥ 5)** : faux « intégrateur » P1 0,50 %, P2 0,88 % (borne sup. 1,79 %), P3 0 %, P6 0,88 % (borne sup. 1,79 %) : le critère S1 est satisfait en agrégé mais **dépassé en borne supérieure pour P2 et P6 pris isolément** ; à surveiller.
- **« Indéterminé » élevé à fort SNR sur les autorégulants** (L = 5, SNR 1 000 : 67 % ; L = 8 : 27 %) : à très faible bruit, une pente résiduelle infime devient significative, la règle refuse alors de conclure « plat » — comportement honnête (jamais « intégrateur » à tort : cf. S1) mais il limite l'utilité de l'aide pour les procédés lents bien mesurés.
- Intégrateurs reconnus : « indéterminé » 6–22 % selon durée et SNR, **jamais classés autorégulants** à L ≥ 5.
- Procédés avec retard dominant, non-linéarités et perturbations en cours d'essai : **non évalués**.

## Usage dans l'application (décidé par ces résultats)
Texte d'aide uniquement, ajouté sous les messages existants quand ils concernent le choix de la famille (refus `fit_integrator_tail`, étude refusée avec une famille autorégulante) ; chaque texte indique la cause mesurée (pente significative et constante / mesure plate / indéterminée) et le rappel de la durée de l'essai. Aucun réglage n'en dépend.
Reproduction : `run_classification.py`, `analyze_classification.py`, `engine/test_response_class.py` ; données `donnees-recourse/classification*`.
