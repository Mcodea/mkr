# Résultats — variation estimée appliquée aussi aux familles compatibles (F12, protocole `protocole-variation-estimee-compatibles-F12.md`) — 2026-12-02

Exécution complète (1 500 cas, indices 33000–33099, politiques adoptées vérifiées ; 0 plantage, 0 doublon, 1 353 analysables). Données : `donnees-recourse/f12-variation-compatibles.jsonl.gz`.

## Verdict (critères figés) : E3 ADOPTÉE (S1, S2, S3 satisfaits ; S1-SOPDT non évaluable)
| Critère | Résultat | Seuil | |
|---|---|---|---|
| S1 inaptes de E3, tous cas | 0/1 200 [0 ; 0,31 %] (D0 : 0/901 ; E2 : 0/1 200) | borne sup. ≤ 1 % | satisfait |
| S1 inaptes de E3, SOPDT | 0/253 [0 ; 1,45 %] | ≤ 1 % si ≥ 367 | non évaluable (253 < 367) |
| S2a couverture E3 − D0 (P2/P3/P6, SNR 200) | +52,8 pt [+46,5 ; +58,7] | ≥ +20 | satisfait |
| S2b (P5 faible) | +91,1 pt [+84,4 ; +96,7] | ≥ +20 | satisfait |
| S3 coût de prudence E3 − E2 | 0 pt [0 ; 0] ; P1 E3 − D0 : 0 ; inaptes E3 − E2 : 0 | ≥ −3 pt ; ≥ −3 pt ; ≤ +0,5 | satisfait |
S4 : temps de réponse E3/E2 : médiane 1,00 (cas communs, n = 1 200).
## Lecture honnête
1. **Ce lot ne contient aucun réglage inapte, ni pour D0 (0/901), ni pour E2, ni pour E3** : il ne **démontre pas** un gain de sécurité de E3 ; il établit qu'appliquer la variation estimée aux familles compatibles **ne coûte rien** (couverture et temps de réponse identiques à E2, aucun inapte).
2. **Contrôle ponctuel (post hoc, non un critère)** : sur le cas inapte de F11c (P2, SNR 20, indice 32072, SOPDT « compatible » réglé sans incertitude quantifiée, Ms 2,16), E3 estime une variation de 16 %, recommande un réglage avec incertitude quantifiée et Ms = 1,65, sûr, avec une réponse plus lente (1,47 s au lieu de 0,94 s). C'est la raison d'être de E3 ; un seul cas ne vaut pas preuve statistique.
3. L'effectif SOPDT (253) ne permet toujours pas de démontrer une borne ≤ 1 % pour E3 seule ; cumul avec d'autres lots à prévoir.
## Décision
E3 est adoptée (politique de réglage : la variation estimée s'applique à toute étude réglée dans l'interface). **Limites** : synthétique ; bruit blanc ; ≠ qualification industrielle.
