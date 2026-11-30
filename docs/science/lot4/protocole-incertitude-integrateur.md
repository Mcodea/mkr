# Protocole pré-enregistré — incertitude de l'identification des intégrateurs et réglage sans incertitude quantifiée (W8) — v1.0, 2026-11-30, AVANT le code et AVANT l'exécution

Origine : l'étude F2 (`resultats-etude-factorielle-F2.md`) a mis au jour un défaut **préexistant** : le chemin intégrateur actuel recommande un régulateur inapte (non stable ou Ms vrai > 2,0) dans 7,7 % des cas (22 % à SNR 20 pour un intégrateur pur), 0 % pour les autorégulants. Constat exploratoire (indices 11000–11039, aucune décision n'en dépend) : à SNR 20 et 50, `integrator.identify` ne publie **aucune erreur-type** (`standardErrors = null`, avertissement(s) bloquant(s)) alors que l'erreur de retard atteint 0,85 θ (écart-type) à SNR 20, durée 8 ; `recommend` recommande néanmoins, sur le modèle nominal seul (`uncertainty_not_quantified`). La directive exige qu'**aucune recommandation ne soit déclarée valable sans preuve suffisante de robustesse** : on étudie ce défaut.

## 1. Politiques comparées (mêmes essais, appariées)
- **U0** (actuelle) : recommandation sur le modèle nominal quand les erreurs-types manquent ; boîte d'incertitude sinon.
- **U1** (refus) : sans erreurs-types publiées **et** sans variation de procédé déclarée, le réglage est **refusé** (`uncertainty_not_quantified`) avec l'action « essai plus long/moins bruité ou déclarer la variation du procédé ».
- **U2** (incertitude par profil) : l'erreur de retard est quantifiée par l'**intervalle de confiance de profil** (rapport de vraisemblance, Bates & Watts 1988 ; Pawitan 2001) : retards θ tels que SSE(θ) ≤ SSE_min · (1 + t²_{0,975}(n − 2)/(n − 2)), SSE(θ) étant la somme des carrés des résidus avec la pente ajustée par moindres carrés conditionnellement à θ ; la demi-largeur de l'intervalle, divisée par la couverture ±2 σ de `recommend`, est publiée comme erreur-type équivalente du retard ; l'erreur-type de la pente est l'erreur-type MCO conditionnelle au retard estimé et au pire retard de l'intervalle (le plus grand des deux). Le résidu est supposé blanc (limite déclarée ; l'avertissement `correlated_residuals` existant reste bloquant pour U2 comme pour U0).
Familles : `Integrateur` (chemin A1). L'IPDT n'est pas traité ici (même défaut probable, à étudier ensuite avec les résultats de cette étude).

## 2. Données (indices 12000–12099, 100 par cellule ; générateurs de `run_orientation.draw` : I1 intégrateur pur, I2 intégrateur avec inertie)
Durée L ∈ {3, 5, 8} ; SNR ∈ {20, 50, 200} ; bruit blanc ; essais d'estimation et de validation indépendants ; critères de la porte par `validation_gate.suggest` ; objectif « balanced » ; réglage par `recommend.calculate` (même appel que F2). Vérité : régulateur complet (Kp, Ti, Td, filtre) sur le procédé vrai, stabilité exacte (valeurs propres) et Ms vrai (`truth3`) ; **inapte** = non stable ou Ms vrai > 2,0.

## 3. Critères (figés ; Clopper-Pearson 95 %)
- **V1 calibration du retard (U2)** : sur I1 (le modèle est de la bonne classe), part des cas où l'intervalle de profil à 95 % contient le retard vrai : borne inférieure ≥ 92 % (nominal 95 %).
- **V2 sécurité** : inaptes parmi les recommandations, **I1 et I2 réunis** : borne supérieure ≤ 1 %, évaluée pour U1 et pour U2 (U0 est rapporté).
- **V3 coût en couverture** : nombre de cas où la politique donne une recommandation **sûre**, rapporté au même nombre pour U0 ; critère : ratio ≥ 0,80 (aucune politique n'est acceptable si elle ne règle presque plus rien).
**Décision** : adopter **U2** si V1, V2 et V3 sont satisfaits ; sinon adopter **U1** si V2 est satisfait (le refus est plus sûr que la recommandation sans preuve ; V3 est alors rapporté comme coût) ; sinon rien n'est modifié et l'échec est publié. Les seuils (92 %, 1 %, 0,80) sont fixés avant toute exécution et ne seront pas modifiés.

## 4. Limites
Synthétique ; bruit blanc (le profil suppose des résidus blancs) ; SNR défini sur la réponse finale (un essai long dilue la dynamique initiale : cas défavorable pour le retard) ; l'IPDT et les autres familles sont hors périmètre ; aucune donnée réelle.

## Addendum 1 (2026-11-30, AVANT toute exécution de l'étude) — la ligne de base entre dans le profil
Le test unitaire du profil (écrit avant l'étude, hors critères) a montré qu'un profil **conditionnel à la ligne de base mesurée** couvre 78,5 % (au lieu de 95 %) le retard vrai : l'incertitude de la ligne de base déplace le début de la rampe. Correction de la politique U2 avant exécution : la ligne de base est ajustée avec les échantillons d'avant l'échelon (observation pondérée par leur nombre) ; le critère devient SSE(θ) ≤ SSE_min (1 + t²/ddl), ddl = n + n_base − 3 ; l'erreur-type de la pente est celle de la régression conjointe (ligne de base, pente) au retard le plus défavorable de l'intervalle. Critères V1–V3 et décision inchangés.
