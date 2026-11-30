# Protocole pré-enregistré — étude factorielle F2 : orientation (O), extension des familles (E), comparaison automatique (C) — v1.0, 2026-11-30, AVANT le code et AVANT l'exécution

Origine : directive du 2026-11-30, point 4 — avant toute adoption définitive : **isoler** les effets de l'orientation, de l'extension des familles et de la comparaison automatique ; **comparer** aussi au chemin intégrateur existant (pas seulement FOPDT/SOPDT) ; vérifier que le **régulateur réellement recommandé est entièrement évalué (Kp, Ti, Td, filtre dérivé)** ; vérifier la stabilité par des méthodes adaptées (valeurs propres de la boucle échantillonnée, pas une simulation de durée finie) ; mesurer **conjointement sécurité, couverture, performance, incertitudes et refus injustifiés** ; **distinguer tous les cas générés des cas exploitables**. Cette étude remplace l'étude F1 (erratum publié) : elle n'en réutilise ni les cas ni les conclusions.

## 1. Bras (tous exécutés sur les MÊMES essais : comparaison appariée)
**Chemins existants** : **A0** = chemin actuel FOPDT/SOPDT (`model_comparison.compare` puis réglage guidé) ; **A1** = chemin intégrateur actuel : l'utilisateur déclare « intégrateur » (`Integrateur` seul : porte de validation puis réglage guidé ; règle de queue R3 adoptée) — évalué sur tous les essais (sécurité d'un mauvais choix) et sur les seuls intégrateurs (domaine du chemin).
**Chaîne à 8 configurations** O × E × C :
- **O** (orientation) : *off* = tous les candidats de l'ensemble E ; *on* = candidats plausibles de `trial_orientation` (dynamique indéterminée → aucun candidat → abstention : l'état actuel, **bloquant**, est volontairement mesuré tel quel avant W6).
- **E** (extension) : *off* = {Intégrateur, FOPDT, SOPDT} ; *on* = + IPDT (`IntegrateurInertie` ; avec O *on*, IPDT est plausible là où Intégrateur l'est).
- **C** (comparaison) : *off* = première famille acceptée par la porte de validation dans l'ordre de nombre de paramètres croissant (Intégrateur, FOPDT, IPDT, SOPDT), sans test F ; *on* = `compare_families` (test F conservé par W4-E1).
Réglage : `recommend.calculate` objectif « balanced », sans optimisation, mêmes entrées que le réglage guidé (retard prudent ; erreurs types ; période = cadence).

## 2. Données (synthétiques, indices 10000–10059 ; générateurs de `run_orientation.draw`)
Procédés P1, P2, P3, P6 (autorégulants), I1, I2 (intégrateurs) ; durée L ∈ {3, 5, 8} ; SNR ∈ {20, 50, 200} ; bruit blanc ; essai d'estimation +A, essai de validation indépendant −A·r (r ∈ [0,5 ; 2]) ; critères de la porte proposés par `validation_gate.suggest` (aucun seuil saisi). 60 tirages par cellule.

## 3. Vérité et mesures (régulateur complet)
Chaque contrôleur recommandé (kp, Ti, Td, filtre) est évalué sur le **procédé vrai** par `truth3.full_behaviour` : **stabilité exacte** de la boucle échantillonnée (valeurs propres, deux schémas d'intégrale ; module dans [1 − 1e-9, 1 + 1e-9] = non stable) et **Ms vrai** (balayage fréquentiel du PID filtré). **Inapte** = non stable ou Ms vrai > 2,0 (seuil déjà employé par les études précédentes ; objectif demandé « balanced » = 1,7). **Sûr** = non inapte. **Performance** : IAE d'un échelon de consigne unitaire en boucle fermée sur le procédé vrai (simulation, horizon 60 (échelle + θ)), contrôle secondaire ; comparaisons appariées seulement.
**Cas exploitable** (défini avant toute lecture) : au moins un des dix bras (A0, A1, 8 configurations) recommande un régulateur **sûr**. Les cas non exploitables (aucun bras ne sait régler) sont rapportés mais exclus des mesures de couverture et de refus injustifié ; **tous les cas générés** sont rapportés à côté.
Mesures par bras : **taux d'inaptes parmi les recommandations** ; **couverture** = part des cas exploitables avec recommandation sûre ; **refus injustifié** = cas exploitable sans recommandation (abstention, refus de la porte ou refus du réglage) ; **performance** (rapport d'IAE apparié) ; **incertitude** : part des recommandations accompagnées d'erreurs types propagées (`uncertaintyQuantified`).

## 4. Critères (figés ; Clopper-Pearson 95 %, comparaisons appariées par bootstrap 95 %)
Une configuration X est **adoptable par défaut** si :
- **G1 sécurité** : inaptes parmi ses recommandations, borne supérieure ≤ 1 % (tous cas générés) ;
- **G2 non-régression de sécurité** : (inaptes X − inaptes A0) apparié, borne supérieure ≤ +0,5 point ;
- **G3 intégrateurs** : couverture des cas exploitables I1 et I2 (L ≥ 5, SNR ≥ 50), borne inférieure ≥ 80 % **pour chacun** ;
- **G4 autorégulants** : couverture des cas exploitables P1, P2, P3, P6 : (X − A0) apparié, borne inférieure ≥ −5 points.
Parmi les configurations qui satisfont G1–G4, la configuration retenue est celle de couverture exploitable globale la plus élevée ; à égalité (IC se recouvrant), celle qui comprend le moins de composantes (O, E, C). Si aucune ne satisfait G1–G4, **rien n'est branché par défaut** et le résultat est publié. **Effets isolés** : contrastes appariés O on−off, E on−off, C on−off (toutes autres choses égales), publiés quelle que soit la décision. **Information sans critère** : performance (IAE), refus injustifiés par cause, cas non exploitables, comparaison à A1.

## 5. Limites
Synthétique ; bruit blanc ; procédés linéaires ; l'orientation est évaluée dans son état bloquant actuel ; « exploitable » dépend de l'ensemble des bras (par construction, un bras ne peut pas être jugé sur un cas que personne ne sait traiter) ; aucune donnée réelle ; une réussite ne vaut pas qualification industrielle.
