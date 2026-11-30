# Résultats — comparaison automatique des familles plausibles (étude F1), 2026-11-30

Protocole figé avant le code et l'exécution : `protocole-comparaison-familles.md`. Module : `engine/family_comparison.py` 1.0.0 (contrat IPC révision 11, opération `compare_families`), 5 tests. **Données synthétiques** : 4 800 cas (P1, P2, P3, P6, I1, I2 × durées L = 2, 3, 5, 8 × SNR 20, 50, 200, 1 000 × 50 cas), 4 414 identifiés (386 échecs d'identification, identiques pour B0 et B1), 0 plantage. B0 = `compare_models` (FOPDT/SOPDT) puis réglage ; B1 = orientation → `compare_families` sur les familles plausibles → réglage (abstention si aucune famille plausible). Réglage inapte = instable (simulation temporelle) ou Ms vrai > 2,0.

## Critères figés
| Critère | Résultat | Seuil | Verdict |
|---|---|---|---|
| G1 sécurité absolue (inaptes parmi les recommandations de B1) | **1 / 795 = 0,13 %**, borne sup. 0,70 % | ≤ 5 % | satisfait |
| G2 non-infériorité (B1 − B0, tous cas) | −1,06 pt, IC [−1,38 ; −0,77] | borne sup. ≤ +1 pt | satisfait |
| **G3 bénéfice** : Intégrateur sélectionné sur les intégrateurs (L ≥ 5, SNR ≥ 50) | **235 / 559 = 42,0 %**, IC [37,9 ; 46,3] | borne inf. ≥ 80 % | **ÉCHEC** |
| G4 faux intégrateur (autorégulants, L ≥ 5) | 0 / 1 469, borne sup. 0,25 % | ≤ 1 % | satisfait |
| G5 abstentions informatives | inaptes de B0 parmi les cas où B1 s'abstient : 47 / 693 = 6,8 % [5,0 ; 8,9] contre un taux de base de 4,5 % | borne inf. > taux de base | satisfait |
**Décision : `compare_families` n'est PAS branché dans l'interface** (G3 non satisfait) ; il reste un outil du moteur, testé, non exposé.

## Ce que montrent les résultats (sans masquer les échecs)
- **Sécurité** : B0 recommande un réglage inapte dans 48 / 1 058 cas (4,5 %, IC [3,4 ; 6,0]) ; B1 dans 1 / 795 (0,13 %). Sur les intégrateurs, B0 ne recommande **jamais** rien (0 / 1 461 : sa liste ne contient pas l'intégrateur) ; B1 recommande dans 430 cas (29,4 %), **tous aptes** (0 / 430).
- **Coût de disponibilité** : couverture B1 − B0 = −6,0 pts sur l'ensemble [−7,4 ; −4,5] ; sur les autorégulants B0 émet 35,8 % et B1 12,4 % (l'orientation, à preuve positive d'établissement, s'abstient tant que le plateau n'est pas prouvé : prix déjà publié du SNR ≳ 55).
- **Pourquoi G3 échoue (diagnostic sur 360 cas I1/I2, L = 5)** : (i) **SNR 50 : 0 % de sélection** — le module intégrateur refuse la queue de l'essai quand la variation de fin d'essai ne dépasse pas 4 × la tolérance déclarée (3 σ ici : il faut un SNR ≳ 100) : règle ancienne du moteur, indépendante de la comparaison (`not_applicable:fit_integrator_tail` sur 29 / 30 cas I1 et 29 / 30 cas I2) ; (ii) **I1 (intégrateur pur + retard) : 28 / 28 sélectionnés à SNR 200, 24 / 24 à 1 000** ; (iii) **I2 (intégrateur + retard du premier ordre) : 11 / 30 à SNR 200, 1 / 30 à 1 000** — la porte **rejette à juste titre** un modèle structurellement inadéquat (`validation_rmse`, `validation_residuals`) : **le catalogue ne contient pas de famille « intégrateur avec constante de temps »**. Lacune de méthode, pas défaut de la comparaison.
- Le critère G3 n'est pas assoupli a posteriori. Pistes pour de nouvelles études pré-enregistrées : famille « intégrateur + retard du premier ordre » ; règle de queue du module intégrateur fondée sur une preuve statistique plutôt que sur 4 × la tolérance saisie ; orientation comme précondition du réglage (le gain de sécurité 4,5 % → 0,13 % est réel mais s'accompagne d'une perte de couverture de 23 pts chez les autorégulants : décision d'ingénierie à arbitrer par le responsable, avec protocole).
## Limites
Synthétique ; bruit blanc ; procédés linéaires ; aucun jeu réel d'intégrateur ; B0 et B1 partagent l'identification et la porte (un biais de la porte les affecte tous deux) ; le critère « inapte » est Ms vrai > 2,0 (conventionnel) ou instable ; sensibilités 1,7 / 2,5 / 3,0 dans `donnees-recourse/familles-resultats.json`. Reproduction : `run_families.py`, `analyze_families.py`, `engine/test_family_comparison.py`.
