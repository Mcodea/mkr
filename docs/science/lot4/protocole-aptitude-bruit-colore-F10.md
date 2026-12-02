# Protocole pré-enregistré — aptitude estimée sous bruit coloré (F10) — v1.0, 2026-12-02, AVANT le code et l'exécution

Motif : F9/F9b (bruit blanc) ont adopté l'estimation automatique de la variation (E2) ; W9b a adopté les politiques de bruit coloré (porte G1E, erreurs-types inflées). La sécurité de E2 **sous bruit AR(1)** n'est pas mesurée (limite déclarée de F9b). Cette étude la mesure, sans modifier ni E2 ni W9b.
## Données
Banc de F9b (`run_fitness2.py`, bras D0 et E2 inchangés, politiques adoptées du moteur), mêmes plantes (P1, P2, P3, P5, P6, construction `run_declared.build`) mais bruit **AR(1)** de même écart-type σ = |réponse finale| / SNR, φ ∈ {0,5 ; 0,9}, SNR ∈ {50, 200}, indices **28000–28049** (50 par cellule) : 5 × 2 × 2 × 50 = 1 000 cas. Graine : (plante, φ×100, SNR, indice, 113).
## Critères (figés ; Clopper-Pearson 95 % ; différences appariées par bootstrap 95 %)
- **S1 sécurité** : inaptes parmi les recommandations de E2 : borne supérieure ≤ 1 % (tous cas) **et** parmi celles de la voie « apte » : borne supérieure ≤ 1 %.
- **S2 non-régression** : couverture (réglage sûr) E2 − D0 : borne inférieure ≥ −1 point sur l'ensemble ; inaptes E2 − D0 : borne supérieure ≤ +0,5 point.
- **S3 information (aucun seuil)** : couverture D0 et E2 par φ, par plante ; états des familles.
**Décision** : si S1 et S2 sont satisfaits, E2 est confirmé sous bruit coloré (limite levée) ; sinon l'estimation automatique doit être restreinte (par exemple au bruit blanc détecté) par un nouveau protocole, et ce résultat est publié. Aucun seuil modifié après lecture.
## Limites
Synthétique ; AR(1) seulement ; P5 : une seule non-linéarité ; effectif modeste (50 par cellule : la borne ≤ 1 % pour 0 échec exige ≥ 367 recommandations, soit au moins ~400 cas exploitables) ; ≠ qualification industrielle.

## Addendum 1 (2026-12-02, avant exécution) — précision, aucun critère modifié
La tolérance de mesure du banc reste celle de F9b (3 σ du bruit de construction), pas celle de W9/W9b (5 σ) ; les plantes sont tirées comme dans `run_declared.build` (longueur 5 constantes de temps).
