# Protocole pré-enregistré — réglage de l'intégrateur avec inertie (IPDT) sans incertitude quantifiée (W8-IPDT) — v1.0, 2026-11-30, AVANT le code et AVANT l'exécution

Origine : étude F2 — 12 des 151 recommandations IPDT sont inaptes (stabilité exacte et Ms vrai) ; l'examen **a posteriori** des données de F2 (aucune décision n'en dépend) montre que ces 12 sont exactement les cas où l'incertitude n'était **pas quantifiée** (`uncertainty_not_quantified`), alors que les 139 recommandations à incertitude quantifiée sont toutes sûres. Politique candidate, définie ici avant toute exécution sur des données neuves :
- **P0** (actuelle) : recommandation sur le modèle nominal quand les erreurs-types manquent ;
- **P1** (refus) : sans erreurs-types publiées (`standardErrors` nul) et sans variation de procédé déclarée, le réglage IPDT est **refusé** (`uncertainty_not_quantified`) avec l'action « essai plus long/moins bruité ou déclarer la variation du procédé ».
## Données (indices 14000–14099 ; I2 = intégrateur avec inertie, générateur de `run_orientation.draw`)
Durée L ∈ {3, 5, 8} ; SNR ∈ {20, 50, 200} ; bruit blanc ; essais d'estimation et de validation indépendants ; critères de la porte par `validation_gate.suggest` ; famille `IntegrateurInertie` ; réglage par `recommend.calculate` (objectif « balanced »). Vérité : régulateur complet évalué sur le procédé vrai (stabilité exacte, Ms vrai) ; **inapte** = non stable ou Ms vrai > 2,0.
## Critères (figés ; Clopper-Pearson 95 %)
- **I1 sécurité** : inaptes parmi les recommandations de P1 : borne supérieure ≤ 1 %. (P0 rapporté.)
- **I2 coût** : recommandations sûres de P1 / recommandations sûres de P0 ≥ 0,80.
- **I3 information** : part des identifications sans erreurs-types (cause du refus), par SNR.
**Décision** : adopter P1 (refus sans incertitude quantifiée, pour la famille IPDT) si I1 et I2 sont satisfaits ; sinon rien n'est modifié et le résultat est publié. Si I2 échoue seul, la piste d'un intervalle de profil pour l'IPDT (3 paramètres non linéaires) fait l'objet d'un protocole distinct.
## Limites
Synthétique ; bruit blanc ; seule la vérité I2 ; la politique ne fournit pas d'incertitude quand elle manque, elle refuse.
