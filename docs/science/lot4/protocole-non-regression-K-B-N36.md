# Protocole N36 — non-régression de l'intégration de K-B (incertitude du retard par vraisemblance de profil)

**Pré-enregistré avant l'exécution.** Suite de `protocole-confirmation-F36b2-F36c.md` §4 (règle 1 : B adopté si S, R, P, N satisfaits ; S, R, P l'ont été sur F36c). Ce protocole instruit **N** : les familles déjà prises en charge ne sont pas dégradées par le moteur intégré.

## Code évalué
Le moteur intégré (`delay_profile.py`, rapports FOPDT 1.5.0 / SOPDT 1.2.0, `recommend` 1.4.0, `fitness` 1.3.0), état de production (porte 1.3.0, K1), commit épinglé par les manifestes. Équivalence avec le bras B du banc F36 vérifiée avant ce protocole (6 cas, 18 sorties, 0 écart). Aucun seuil, aucune limite d'objectif, aucun critère n'est modifié.

## Campagnes (mêmes cas, mêmes graines que les campagnes d'origine)
| Campagne N36 | Exécuteur (inchangé) | Cas | Campagne d'origine | Analyse et critères d'origine |
|---|---|---|---|---|
| n36a | run_f32a.py (SOPDT P0–P6, blanc) | 5 994 | F32a | `analyze_f23.py` : S1 (SOPDT robustes inaptes, borne ≤ 1 %), S2 (toutes familles), S3 |
| n36b | run_f32b.py (intégrateurs AR(1)) | 4 800 | F32b | `analyze_f19.py` : R1, R2 |
| n36c | run_f32c.py (intégrateurs blanc) | 3 200 | F32c | `analyze_f19.py` : R1, R2 |
| n36d | run_f33.py (compromis par objectif, 1.3.0) | 3 200 | F33 | `analyze_f24.py` : T1–T3 |
| n36e | run_f34.py (sécurité par objectif, AR(1)) | 4 800 | F34 | `analyze_f24.py` : T1–T3 |

## Critères (tous figés avant résultats)
1. **N-critères d'origine** : chaque jeu de critères de son protocole d'origine reste satisfait (mêmes seuils, mêmes verdicts « non évaluable » conservés tels quels).
2. **N-stabilité (bloquant)** : aucun réglage instable parmi les recommandés, tous objectifs, toutes campagnes N36.
3. **N-identité (information)** : par rapport aux données d'origine (mêmes clés), nombre de cas dont l'issue ou le Ms change, par famille retenue. Attendu : **aucun changement pour les familles intégrateur/IPDT** (la clé de retard n'est transmise qu'à FOPDT/SOPDT) ; tout écart sur ces familles est instruit, non toléré silencieusement.
4. **Perte de recommandations sûres** (information, par objectif) : réglages sûrs d'origine devenus refus, pour les familles FOPDT/SOPDT.

## Décision (règle figée)
Si 1 et 2 sont satisfaits, K-B est **adopté** (le moteur intégré est la référence). Sinon : K-B n'est pas adopté en l'état ; instruction des écarts ; repli sur K-C ou nouvelle conception, avec nouveau protocole.

## Limites
Synthétique ; mêmes plans d'expérience que les campagnes d'origine ; ni boucle fermée ni données physiques ; aucune qualification industrielle. F1/F2/F4–F7 et les campagnes FOPDT restent non rejouées (backlog).
