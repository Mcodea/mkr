# Protocole pré-enregistré — sécurité des réglages issus d'un SOPDT par la chaîne actuelle (F9c) — v1.0, 2026-12-01, AVANT le code et l'exécution

Motif : l'erratum du banc (`erratum-harnais-sopdt.md`) et F9b (`resultats-aptitude-estimee-F9b.md`, V0 SOPDT : 0/188 inaptes, borne supérieure 1,94 % > 1 % : effectif insuffisant) laissent non démontrée à 1 % la sécurité des recommandations SOPDT de la chaîne par défaut actuelle (bras D0 : porte, F-test, réglage avec erreurs-types SOPDT à trois clés).
## Données
Banc `run_fitness2.py` (bras D0 seul, inchangé) ; familles de procédé P2, P3, P6 (celles qui conduisent à un SOPDT) × SNR 20/50/200 × indices 26000–26199 (200 par cellule, 1 800 cas) ; graines et construction des cas inchangées. Les cas de F9b ne sont pas réutilisés pour le critère principal (indépendance) ; ils sont ajoutés pour le critère combiné.
## Critères (figés ; Clopper-Pearson 95 %)
- **C1 (principal)** : parmi les recommandations de D0 dont la famille retenue est SOPDT (nouvelles données seules), inaptes : borne supérieure ≤ 1 % ; effectif minimal requis : 299 recommandations SOPDT (sans inapte) — si l'effectif est inférieur, le critère est déclaré « non évaluable », pas satisfait.
- **C2 (combiné)** : mêmes recommandations, nouvelles données + F9b : borne supérieure ≤ 1 %.
- **C3 (information)** : inaptes de D0 toutes familles confondues et par famille retenue.
**Si C1 ou C2 échoue** (au moins un inapte ne suffit pas à échouer si la borne reste ≤ 1 %) : les décisions W9b et F3 sont rouvertes par un nouveau protocole ; aucune modification de seuil. Aucun seuil modifié après lecture.
## Limites
Synthétique ; bruit blanc (la section coloré relève de W9b) ; plantes P2/P3/P6 seulement ; ≠ qualification industrielle.
