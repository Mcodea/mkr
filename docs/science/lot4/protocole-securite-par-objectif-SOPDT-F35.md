# Protocole F35 — sécurité par objectif pour les procédés autorégulants (P2/P3/P6), bruit blanc et AR(1)

**Pré-enregistré avant tout code et avant tout résultat.**

## Motif
Les trois objectifs de réglage (robuste Ms ≤ 1,4 ; équilibré 1,7 ; performance 2,0) ont été vérifiés par F24/F33 (blanc) et F34 (AR(1)) **uniquement sur les intégrateurs I1/I2**. Pour les procédés autorégulants (familles P2 SOPDT surtout, P3, P6 ; sélection FOPDT/SOPDT), seul l'objectif **équilibré** a été mesuré (F23 : S1 1/1 090 [0,002 ; 0,51 %]). L'objectif « performance » (Ms ≤ 2,0) coïncide avec le critère d'ineptie (Ms vrai > 2,0) et n'a aucune marge ; F23 a déjà montré un inapte (P6/L3/SNR20, Ms 2,22, P0 aussi inapte) à l'objectif équilibré. La sécurité par objectif des procédés autorégulants n'est donc **pas démontrée** : c'est une lacune de la revendication présentée à l'utilisateur (trois objectifs proposés pour tous les procédés).

## Plan
- Chaîne de production `run_f19` avec réglage répété pour les trois objectifs (`run_f24.p1_by_objective`, inchangé), familles **P2/P3/P6**, SNR {20, 50, 200}, L {3, 5, 8} (cellules de F23), 222 indices par cellule (**5 994 cas par campagne**) :
  - **F35a** : bruit blanc, indices neufs **94000–94221** ;
  - **F35b** : bruit AR(1) φ = 0,9, indices neufs **95000–95221**.
- Politiques : état de production 1.3.0 (Bartlett + K1), enregistrées dans chaque ligne.
- Bancs `run_f35a.py`, `run_f35b.py` ; manifestes `f35a.json`, `f35b.json` (code et arbre `engine` épinglés, 16 lots) ; analyseur **inchangé** `analyze_f24.py` ; 10 clés recalculées localement par campagne.

## Critères (ceux de F24, par campagne)
- **T1** par objectif : inaptes parmi les recommandations **robustes** (variation estimée disponible), borne supérieure de Clopper–Pearson 95 % ≤ 1 % ; effectif minimal 367 sans inapte, sinon « non évaluable ». Verdicts indépendants par objectif et par campagne.
- **T2** : l'objectif équilibré tient T1 (reproduit F23 sur des indices neufs).
- **T3** (information) : compromis IAE, ordre des objectifs, refus par objectif, couverture ; cas inaptes détaillés (famille, L, SNR, Ms) ; sélection FOPDT/SOPDT parmi les recommandations.

## Règle de décision (figée)
T1 satisfait ⇒ sécurité démontrée pour l'objectif, la campagne et les cellules concernées. T1 non satisfait ou non évaluable pour un objectif ⇒ analyse des cas inaptes (strates, mécanisme) ; **aucun seuil ni limite d'objectif modifié** ; l'objectif concerné est présenté, pour les procédés autorégulants, avec la mention « sécurité non démontrée » (note moteur + écran, texte FR/EN à valider) jusqu'à un protocole distinct sur indices neufs ; résultats publiés, y compris défavorables.

## Limites déclarées d'avance
Synthétique ; P2/P3/P6 seulement (pas d'ordre supérieur ni retard dominant hors cellules) ; φ = 0,9 seul ; pas de perturbation de charge ; la couverture en AR(1) est attendue réduite (une sécurité sur peu de cas est « non évaluable », pas démontrée) ; non qualifié industriellement.
