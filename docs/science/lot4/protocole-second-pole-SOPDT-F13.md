# Protocole pré-enregistré — propagation de l'incertitude du second pôle SOPDT (F13) — v1.0, 2026-12-02, AVANT le code et l'exécution

## Motif
Le réglage guidé juge la robustesse sur la boîte (gain, τ1, retard) : 8 coins + nominal. Pour un SOPDT, l'erreur-type du second pôle τ2 est publiée par le moteur (`standardErrors.secondTauSeconds`) mais **écartée** (contrat à trois clés, `erratum-harnais-sopdt.md`) ; le réglage porte la note `second_pole_uncertainty_not_propagated`. τ2 est pourtant (i) annulé par le terme dérivé quand τ2 > θ (Skogestad 2003, SIMC) : une erreur sur τ2 dégrade directement cette annulation ; (ii) absorbé dans le retard effectif par la règle de la moitié sinon : θ_eff = θ + τ2/2. Ni l'un ni l'autre n'est couvert par la boîte actuelle. F9c/F9d/F11 ont mesuré 0 inapte sur la chaîne actuelle, mais sur des plantes à second pôle bien identifié ; la sécurité quand τ2 est mal déterminé n'est pas démontrée.

## Changement évalué (bras D1) — défini ici, implémenté après ce commit
`recommend.calculate` accepte une quatrième erreur-type **facultative** `secondTauSeconds` (famille SOPDT uniquement ; trois clés = comportement historique inchangé, avec sa note). Quand elle est fournie, la boîte devient (gain, τ1, τ2, retard) avec demi-largeur de τ2 = max(COVERAGE·SE(τ2), fraction de variation·τ2) — **mêmes règles que les autres paramètres** (COVERAGE = 2, aucune constante nouvelle), soit 16 coins + nominal. Un coin où τ2 − h ≤ 0 exclut le modèle (refus `parameter_uncertainty_excludes_the_model`, comme pour τ1 et le gain). Le second pôle est pris tel que τ2 ≤ τ1 sur chaque coin (au besoin τ2 est borné par τ1 du même coin ; le domaine de l'identification est 0 < τ2 ≤ τ1). Le réglage lui-même (SIMC, nominal) est inchangé ; seul le jugement de robustesse l'est. `fitness.guided_payload` et l'application (C# `FitStandardErrors`, charge utile de `RecommendTuningAsyncCore`) transmettent la quatrième clé pour SOPDT.

## Données
Banc `run_fitness3.py` (bras D0, politiques adoptées) étendu à un second bras D1 sur **les mêmes cas** (comparaison appariée) ; P2, P3, P6 × SNR 20/50/200 × indices **28000–28399** (400 par cellule, 3 600 cas), indépendants de F9b/F9c/F9d/F11/F12. Vérité : `truth3.inept` sur la plante vraie (comme F9c). Reprise JSONL.

## Critères (figés ; Clopper-Pearson bilatéral 95 %)
- **C1 (sécurité de D1, principal)** : parmi les recommandations de D1 dont la famille retenue est SOPDT, inaptes : borne supérieure ≤ 1 % ; effectif minimal 367 recommandations SOPDT sans inapte, sinon « non évaluable ».
- **C2 (non-régression appariée)** : nombre de cas où D1 recommande un réglage inapte alors que D0 n'en recommande pas : 0 attendu ; tout cas est publié et analysé.
- **C3 (strate à second pôle mal déterminé, information principale)** : strate SE(τ2)/τ2 ≥ 0,3 (seuil de lecture de la strate, **non** un seuil de décision) : inaptes D0 vs D1 avec bornes, et part de refus ajoutée par D1.
- **C4 (coût, information)** : part des recommandations D0 devenues refus en D1 et rapport médian des constantes de temps de boucle D1/D0 ; aucun critère d'acceptation (un refus ou un réglage plus lent est le prix d'une robustesse jugée sur l'incertitude réelle).
**Adoption de D1 comme défaut** si C1 et C2 sont satisfaits. Si C1 est « non évaluable » ou échoue : D1 reste disponible mais l'état du défaut est inchangé et la limite est publiée. Si C2 échoue : analyse des cas, aucun seuil modifié. Aucun seuil ni constante modifiés après lecture.

## Tests déterministes préalables (écrits avec le code, indépendants de l'étude)
Boîte à 16 coins ; exclusion si τ2 − h ≤ 0 ; trois clés = note historique ; quatre clés hors SOPDT = refus d'entrée ; monotonie (une SE(τ2) plus grande ne peut que durcir la décision) ; contrat C# ↔ Python.

## Limites
Synthétique ; bruit blanc ; P2/P3/P6 ; la boîte reste un jugement aux coins (limites : F14) ; ≠ qualification industrielle.
