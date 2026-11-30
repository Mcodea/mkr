# ADR 0013 — Famille « intégrateur avec constante de temps et retard » (IPDT), règle de queue statistique et politiques d'incertitude

**Statut** : accepté (2026-11-30) pour ce qui est adopté par protocoles pré-enregistrés ; le reste est explicitement non adopté. **Qualification** : modèle logiciel testé sur données synthétiques ; aucune qualification industrielle.

## Contexte
La directive du 2026-11-30 demandait d'étendre les familles (intégrateur avec inertie, Skogestad 2003), de justifier statistiquement la règle de queue de l'intégrateur, de ne pas laisser l'orientation bloquer, de vérifier le régulateur complet (Kp, Ti, Td, filtre), la stabilité de la boucle échantillonnée et de mesurer ensemble sécurité, couverture, performance, incertitudes et refus injustifiés.

## Décisions (chacune appuyée par un protocole figé avant exécution, `docs/science/lot4/`)
1. **Stabilité exacte de la boucle échantillonnée** par valeurs propres (`sampled_stability.py`, Åström & Wittenmark) ; la simulation de durée finie n'est plus une décision.
2. **Famille IPDT** `K e^{−θs}/(s(τs+1))` : identification `ipdt.py`, porte de validation, comparaison de familles ; réglage `recommend_ipdt.py` : SIMC pour intégrateur avec inertie (Skogestad 2003, Kc = 1/(K(τc+θ)), τI = 4(τc+θ), τD = τ en forme série), règle de la moitié si τ ≤ θ, robustesse sur les coins de la boîte d'incertitude, stabilité exacte + Ms échantillonné ; **refus sans incertitude quantifiée** (étude W8-IPDT : 23,6 % → 0 % d'inaptes).
3. **Règle de queue de l'intégrateur** : test de pentes à erreur-type robuste à l'autocorrélation (Newey & West 1987) « pente finale significative sans ralentissement démontré » (`tail_test.py`, R3) ; R1 (pentes égales) rejetée car elle refusait les intégrateurs avec inertie (publié). Ancienne règle conservée en avertissement.
4. **Incertitude de l'intégrateur** : intervalle de profil de vraisemblance à 99 % du retard (ligne de base ajustée) alimentant la boîte d'incertitude du réglage guidé ; la politique à 95 % a été rejetée (calibration), 99 % adoptée sur données neuves.
5. **Test de comparaison FOPDT/SOPDT** : le test F actuel est conservé (Diebold-Mariano/HLN et Clark-West étudiés, moins puissants et légèrement libéraux) ; conclusion à trois états (compatible / incompatibilité démontrée / données insuffisantes) dans `compare_families` 1.1.0.
6. **Orientation** : la politique v2 (bloquante) reste le défaut ; la politique v3 « aide » (critère d'intégrateur R3, examen de plusieurs familles si indéterminé en boucle ouverte) est implémentée derrière un paramètre et soumise à l'étude F3 ; elle n'est adoptée que si les critères figés sont satisfaits.

## Conséquences
- Aucune configuration orientation × extension × comparaison n'est branchée par défaut (étude F2).
- Les politiques d'incertitude (W8) corrigent un défaut préexistant du chemin intégrateur (7,7 % d'inaptes) mais ne qualifient pas le réglage.
- Limites : synthétique, bruit gaussien ; pas de boucle fermée ni de non-linéarité dans ces études ; aucune donnée réelle d'intégrateur ; le profil de vraisemblance suppose des résidus blancs.

## Références
Skogestad (2003) J. Process Control 13:291-309 ; Åström & Hägglund (2006) Advanced PID Control ; Åström & Wittenmark, Computer-Controlled Systems ; Newey & West (1987) Econometrica 55:703-708 ; Diebold & Mariano (1995) ; Harvey, Leybourne & Newbold (1997) ; Clark & West (2007) ; Bates & Watts (1988) Nonlinear Regression Analysis ; Pawitan (2001) In All Likelihood ; Clopper & Pearson (1934).

## Addendum (2026-11-30, soir) — orientation v3 et bruit coloré adoptés
7. **Orientation « aide » (v3)** adoptée par défaut après F3 et sa confirmation (`resultats-orientation-aide-F3.md`) : critère d'intégrateur R3, familles examinées quand la dynamique est indéterminée en boucle ouverte, aucune famille imposée.
8. **Bruit coloré (W9b)** adopté (`resultats-bruit-colore-W9b.md`) : la porte compare la corrélation des résidus à celle du bruit mesuré sur les paliers (≥ 40 points) ; les erreurs-types sont publiées malgré des résidus corrélés, inflées de √(n/n_eff) (Bretherton et al. 1999). Sous bruit AR(1) la couverture passe de 0 % à ≈ 92 % avec 0,1 % d'inaptes. Politiques historiques conservées (`legacy_policies.py`) pour la reproductibilité.
