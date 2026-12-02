# Protocole pré-enregistré — F12 : variation estimée appliquée aussi aux familles « compatibles » — v1.0, 2026-12-02, AVANT le code et l'exécution

Motif : F11c a montré 1 réglage inapte sur 374 recommandations SOPDT de la chaîne par défaut (borne 1,48 % > 1 %), réglé **sans incertitude quantifiée** (nominal seul : Ms vrai 2,16). E2 n'applique la variation estimée qu'aux familles refusées par la porte (« apte »). Méthode candidate **E3** : pour **toute** famille retenue (compatible ou apte), la variation estimée ν̂ = max(ε de validation, variation entre essais, 0,001) est calculée (elle l'est déjà pour E2) et transmise au réglage guidé ; une famille compatible dont ν̂ > 0,5 ou pour laquelle aucun réglage robuste n'existe pour ν̂ passe à l'état « inapte » (pas de recommandation). Aucune constante nouvelle.
## Données
Banc `run_fitness9.py` (politiques adoptées, vérifiées) étendu d'un bras E3 ; bras D0, E2, E3 ; grille F9b (P1, P2, P3, P5, P6 × SNR 20/50/200 × 100 = 1 500 cas) ; indices **33000–33099**.
## Critères (figés ; Clopper-Pearson 95 % ; différences appariées par bootstrap 95 %)
- **S1 sécurité de E3** : inaptes parmi les recommandations de E3 : borne sup. ≤ 1 % (tous cas) ; et parmi celles dont la famille est SOPDT : borne sup. ≤ 1 % si ≥ 367 recommandations SOPDT, sinon « non évaluable » (alors le cumul avec les 374 SOPDT de F11a+F11c ne s'applique pas à E3 : seule D0 y figure).
- **S2 bénéfice conservé** : couverture E3 − D0 : borne inf. ≥ +20 pt pour (a) P2, P3, P6 à SNR 200, (b) P5 avec |κ| ≤ 0,23.
- **S3 coût de prudence borné** : couverture E3 − E2 sur l'ensemble : borne inf. ≥ −3 points ; couverture E3 − D0 sur P1 : borne inf. ≥ −3 points ; inaptes E3 − E2 : borne sup. ≤ +0,5 point.
- **S4 information** : inaptes de D0, E2, E3 ; temps de réponse E3/E2 (médiane).
**Décision** : si S1–S3 satisfaits, E3 devient la politique de réglage (variation estimée appliquée à toute étude réglée) ; sinon rien n'est modifié et le résultat est publié. Aucun seuil modifié après lecture.
## Limites
Synthétique ; bruit blanc ; ≠ qualification industrielle ; l'effectif de SOPDT peut empêcher l'évaluation de S1-SOPDT.
