# Protocole pré-enregistré — tolérance de modèle déclarée par l'utilisateur (F5) — v1.0, 2026-12-01, AVANT le code et AVANT l'exécution

Origine : F4 (`resultats-non-linearite-F4.md`) : la chaîne par défaut refuse 100 % des cas de Hammerstein, même faibles (|κ| ≈ 0,1), car le critère de RMSE (≈ 2 écarts-types du bruit de palier) exige un modèle qui explique les données au niveau du bruit : presque tout procédé réel, légèrement non linéaire, serait refusé. Directive : l'utilisateur ne définit pas de seuil statistique, mais garde des **préférences simples** ; le réglage guidé demande déjà la **variation attendue du procédé (%)**. F5 étudie un critère d'adéquation **dérivé de cette seule préférence**.
## Règle candidate D (`validation_gate.reasons(..., variation=ν)`, ν = variation déclarée en fraction, 0 < ν ≤ 0,5)
Soit R = max |observé − ligne de base| sur l'essai de validation (amplitude de la réponse). Une erreur de modèle de l'ordre de la variation déclarée (gain, constante de temps ou retard à ± ν) produit une erreur de prédiction de l'ordre de ν R : l'ensemble d'incertitude du réglage (`recommend`, coins à ± ν) couvre exactement ce cas.
- `validation_rmse` si RMSE > max(RMSE_défaut, ν R) ;
- `validation_residuals` : **non évalué** quand RMSE ≤ ν R (une erreur de structure de l'ordre de la variation déclarée est, par déclaration, acceptable ; elle est couverte par les coins) ; sinon règle inchangée ;
- avertissements bloquants (`parameter_bound`, `short_horizon`, `fast_pole_resolution`, `ill_conditioned`, `integrator_validation_tail`) **inchangés** ;
- le réglage est calculé avec `processVariationPercent = 100 ν` (coins du réglage guidé).
Aucune constante nouvelle : ν est la préférence déclarée.
## Données et bras (indices 20000–20099 ; chaîne par défaut actuelle, tolérance du banc 3 σ)
Procédés : **P5** (Hammerstein, κ ∈ ±[0,1 ; 0,5], mêmes générateurs que F4) et **P1** (FOPDT linéaire, contrôle) ; L ∈ {3, 5, 8} ; SNR ∈ {20, 50, 200} ; bruit blanc ; 100 tirages par cellule (1 800 cas). Bras : **D0** (aucune déclaration : chaîne actuelle) ; **D10, D20, D30** (ν = 0,10 ; 0,20 ; 0,30 appliquée à **tous** les cas, y compris ceux où la déclaration serait fausse : l'utilisateur peut se tromper). Vérité : régulateur complet évalué sur le procédé vrai ; P1 : stabilité exacte et Ms vrai ; P5 : procédé linéarisé au point de fonctionnement (gain incrémental K(1 + 2κ)) **et** simulation temporelle de la boucle non linéaire (bornée, revenue à ±10 % de la consigne) ; **inapte** = instable, Ms > 2,0 ou boucle non linéaire non revenue.
## Critères (figés ; Clopper-Pearson 95 % ; comparaisons appariées par bootstrap 95 %) — évalués séparément pour chaque ν
- **S1 sécurité** : inaptes parmi les recommandations, tous cas P1 + P5 : borne supérieure ≤ 1 %.
- **S2 bénéfice** : cas P5 avec |κ| ≤ 0,23 : couverture (recommandation sûre / cas) de Dν − D0 : borne inférieure ≥ +20 points.
- **S3 non-régression sur le procédé linéaire** (P1) : couverture Dν − D0 ≥ −1 point (borne inférieure) ; inaptes Dν − D0 ≤ +0,5 point (borne supérieure).
**Décision** : chaque ν qui satisfait S1–S3 est dit **adopté comme mécanisme possible** ; le branchement dans l'interface (nouvelle saisie de la variation attendue avant l'estimation, aujourd'hui demandée seulement au réglage) **requiert l'autorisation de l'utilisateur** (écran validé) et sera demandé ; sans autorisation le moteur reste inchangé par défaut. Si aucun ν ne satisfait S1–S3, rien n'est modifié et le résultat est publié. Information : refus par cause, couverture par tercile de |κ|.
## Limites
Synthétique ; une non-linéarité statique ; la variation déclarée est une préférence : une déclaration fausse est mesurée (|κ| élevé) mais pas tous les types d'erreur ; aucune donnée réelle.
