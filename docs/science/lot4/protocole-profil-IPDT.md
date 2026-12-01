# Protocole pré-enregistré — région de confiance de profil pour l'intégrateur avec inertie (W8-IPDT2) — v1.0, 2026-12-01, AVANT le code et AVANT l'exécution

Origine : W8-IPDT (`resultats-incertitude-ipdt.md`) : la politique adoptée **refuse** tout réglage IPDT sans erreurs-types ; ce refus concerne 43 % des essais à SNR 20, 24 % à SNR 50 (causes : `delay_resolution`, `lag_resolution`, `parameter_bound`, `short_horizon` — l'identification est mal déterminée). Comme pour l'intégrateur pur (W8 v2), une **région de confiance de profil de vraisemblance** décrit honnêtement ce mal-déterminé et peut permettre un réglage robuste là où le refus est aujourd'hui systématique.
## Méthode candidate P2 (`ipdt.profile_region`)
Modèle y = b + s·c(t ; τ, θ), s = K A, c = t′ − τ(1 − e^{−t′/τ}), t′ = max(t − θ, 0) ; b et s sont **ajustés conditionnellement** à (τ, θ) (la ligne de base avec les échantillons d'avant l'échelon, comme pour l'intégrateur) ; grille de τ (50 valeurs log-espacées de cadence/4 à l'horizon) × θ (de 0 à l'horizon/2, pas max(cadence/4, horizon/600)). **Région** : SSE(τ, θ) ≤ SSE_min (1 + (n/n_eff) · 2 F_{0,99}(2, ddl)/ddl), ddl = n + n_base − 4, inflation n/n_eff = (1 + ρ̂)/(1 − ρ̂) (politique bruit coloré adoptée). Erreurs-types équivalentes publiées : τ et θ : max(valeur estimée − borne basse ; borne haute − valeur estimée)/2 ; gain : erreur-type de régression maximale sur la région, ramenée à K. Le réglage guidé utilise ces erreurs-types **à la place** des erreurs locales (comme pour l'intégrateur pur).
## Données (indices 22000–22099 ; I2 de `run_orientation.draw`, procédé IPDT exact)
Durée L ∈ {3, 5, 8} ; SNR ∈ {20, 50, 200} ; bruit blanc ; 900 cas ; porte de validation par `validation_gate.suggest` ; réglage guidé `recommend.calculate` « balanced », famille IPDT ; vérité : régulateur complet sur le procédé vrai (stabilité exacte, Ms vrai ; inapte = instable ou Ms > 2,0). Bras : **P1** (politique actuelle adoptée : refus sans erreurs-types locales) ; **P2** (région de profil).
## Critères (figés ; Clopper-Pearson 95 %)
- **R1 calibration** : la vérité (τ, θ) est dans la région : borne inférieure ≥ 92 %.
- **R2 sécurité** : inaptes parmi les recommandations de P2 : borne supérieure ≤ 1 %.
- **R3 bénéfice** : (recommandations sûres de P2) / (recommandations sûres de P1) ≥ 1,20.
**Décision** : P2 est adoptée (région de profil publiée par `ipdt.identify`, utilisée par le réglage guidé) si R1–R3 sont satisfaits ; sinon P1 reste en vigueur. Aucun seuil modifié après lecture.
## Limites
Synthétique ; bruit blanc ; IPDT exact ; la région est un rapport de vraisemblance asymptotique (ddl fini, deux paramètres non linéaires) ; aucune donnée réelle.

## Addendum 1 (2026-12-01, AVANT toute exécution de l'étude) — discrétisation
Un premier essai unitaire sur données **sans bruit** a montré qu'une région d'une seule cellule de grille peut manquer la vérité. Précision de la méthode, avant exécution : chaque borne de τ et de θ est **élargie d'une maille de grille** (voisin géométrique pour τ ; un pas pour θ), et le pas de θ est max(cadence/4, horizon/1000). Critères R1–R3 inchangés.
