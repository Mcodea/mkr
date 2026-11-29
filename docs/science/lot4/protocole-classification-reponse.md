# Protocole pré-enregistré — classification de la réponse indicielle (intégrateur / autorégulant / indéterminé) — v1.0, 2026-11-29, AVANT le code et l'exécution

Origine : audit `audit-parcours-industriel.md`, écart 2 : l'utilisateur choisit encore la famille d'identification ; un mauvais choix produit un refus (`fit_integrator_tail`, ajustement refusé par la porte). Objectif : une **aide** qui dit, à partir d'une observation unique et expliquée, si la mesure se stabilise (procédé autorégulant), continue de dériver à pente constante (procédé intégrateur) ou si l'essai ne permet pas de trancher. **Ce n'est pas une sélection automatique** : l'utilisateur garde le choix ; aucun réglage n'en dépend ; aucune nouvelle méthode d'identification.

## Règle (aucun seuil nouveau : un seul niveau de confiance, 99 %, déjà la convention du moteur — Ljung `LJUNG_Z_99`, Grubbs 1 %)
Sur le plateau final de l'essai (après l'échelon), partager la seconde moitié des échantillons en deux quarts Q1, Q2 et estimer, par moindres carrés ordinaires, la pente s₁, s₂ et son erreur type SE₁, SE₂ (Draper & Smith, *Applied Regression Analysis*, 3e éd., 1998 ; bruit supposé indépendant, **sans hypothèse sur le procédé**). Avec t = quantile de Student à 99 % bilatéral (n − 2 degrés de liberté) :
- **autorégulant** : |s₂| ≤ t·SE₂ (la pente du dernier quart n'est pas significativement non nulle) ;
- **intégrateur** : s₁ et s₂ significatives et de même signe, **et** |s₁ − s₂| ≤ t·√(SE₁² + SE₂²) (pente constante : un procédé autorégulant non établi a une pente qui décroît) ;
- **indéterminé** sinon (essai trop court, bruit trop fort, ou dynamique lente) : l'aide demande de prolonger l'essai, sans trancher.
La sortie donne s₁, s₂, SE₁, SE₂, la catégorie et la cause en clair.

## Expérience (données synthétiques fraîches, jamais utilisées)
Familles **autorégulantes** : FOPDT (P1), SOPDT (P2), chaîne de retards (P3), réponse inverse (P6) du générateur de l'étude ; familles **intégratrices** : intégrateur pur avec retard (I1), intégrateur avec retard et un retard du premier ordre (I2). Durée de l'essai après l'échelon L ∈ {3, 5, 8} × (constante de temps dominante + retard) pour les autorégulants ; pour les intégrateurs, L ∈ {3, 5, 8} × (retard + temps de montée équivalent = 1 / (|K| amplitude / amplitude de réponse cible)) défini dans le script avant exécution. Bruit gaussien blanc d'écart type σ = |réponse finale| / SNR, SNR ∈ {20, 50, 200, 1000}. 100 cas par cellule (famille × L × SNR), graines distinctes (indices 5000–5099), sans l'identification (classification seule).
## Critères d'adoption comme aide affichée (figés)
- **S1 spécificité** : pour L ≥ 5, part d'autorégulants classés « intégrateur » : borne supérieure de Clopper-Pearson 95 % ≤ 1 %.
- **S2 sensibilité** : pour L ≥ 5 et SNR ≥ 50, part d'intégrateurs classés « intégrateur » : borne inférieure de Clopper-Pearson 95 % ≥ 90 %.
- **S3 couverture honnête** : la part « indéterminé » est **rapportée par cellule** ; aucun critère ne la réduit (un essai trop court doit rester indéterminé) ; une classification erronée dans une cellule L = 3 est rapportée, pas masquée.
- **S4 inversion** : part d'intégrateurs classés « autorégulant » (erreur grave) pour L ≥ 5 : borne supérieure ≤ 1 %.
Adoption seulement si S1, S2 et S4 sont satisfaits ; sinon l'aide n'est pas affichée et le résultat est publié. Vérification de non-régression sur les **jeux réels** disponibles : S03 et S04 (autorégulants connus) doivent être classés « autorégulant » ou « indéterminé », jamais « intégrateur ». Synthétique ≠ expérimental ; aucun jeu réel d'intégrateur n'est disponible, ce qui est déclaré comme limite.
