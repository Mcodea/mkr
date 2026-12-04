# Protocole pré-enregistré — sécurité des recommandations SOPDT sur la chaîne de production (F23) — v1.0, 2026-12-04, AVANT l'analyse (le banc `run_f23.py` a seulement été vérifié sur 6 cas pour son bon fonctionnement, sans lire de critère)

## Motif
F13 : 3/750 recommandations SOPDT inaptes (0,40 %, borne 1,16 % > 1 %), tous « sans incertitude quantifiée » (bras D0 de l'époque) ; F12 : chaîne de l'application (variation estimée E3) 0/253 SOPDT, borne 1,45 %, effectif < 367 : **non démontré ≤ 1 %**. Il manque une démonstration, sur la chaîne de production actuelle et un effectif suffisant, que les réglages SOPDT recommandés (présentés comme robustes) tiennent le critère de sécurité du programme (borne supérieure ≤ 1 %).

## Plan
Banc `run_f23.py` = `run_f19.py` (chaîne de production **inchangée** : `trial_orientation` v3 → `family_comparison.compare` → `fitness.assess` avec variation estimée (E3) → `guided_payload` → `recommend.calculate`) ; plantes P2, P3, P6 du générateur de l'étude factorielle (`run_factorial3.build`), SNR ∈ {20, 50, 200}, longueur d'essai ∈ {3, 5, 8} (unités du générateur), bruit blanc, indices **85000–85221** (222 par cellule, 5 994 cas), disjoints de toute étude précédente. Politiques adoptées enregistrées. Exécution par l'infrastructure de campagnes (manifeste, graine vide, 16 lots, code épinglé). Bras P0 = réglage avec erreurs-types de profil seules ; P1 = production. Vérité = `truth3.inept` (Ms vrai > 2,0 ou instable) sur la plante vraie.

## Critères (figés ; Clopper–Pearson bilatéral 95 % ; analyseur `analyze_f23.py`, écrit après ce protocole)
- **S1 (principal)** : parmi les recommandations **robustes** de P1 (variation estimée disponible, sans échec d'estimation) dont la famille retenue est **SOPDT** : inaptes, borne supérieure ≤ 1 % ; effectif minimal 367 sans inapte, sinon « non évaluable ».
- **S2** : toutes familles retenues (FOPDT, SOPDT, autres) confondues, recommandations robustes de P1 : même borne ≤ 1 %.
- **S3** : cas où P1 est inapte alors que P0 ne l'est pas : 0 attendu ; tout cas publié.
- **S4 (information, pas un critère)** : recommandations indicatives (non robustes), refus ajoutés par P1 vs P0, strates famille vraie × SNR × longueur, part de SOPDT retenus, composition des inaptes de P0.
**Décisions préalables.** S1 et S3 satisfaits ⇒ sécurité des recommandations SOPDT robustes **démontrée sur ces cellules (synthétique)** ; S1 « non évaluable » ⇒ effectif insuffisant, publier la borne atteinte et prévoir un lot complémentaire ; S1 ou S3 non satisfait ⇒ analyse des cas inaptes (mécanisme), correction **justifiée par une référence** puis nouveau protocole sur indices neufs ; aucune modification de seuil ni de critère.

## Limites
Synthétique, bruit blanc, P2/P3/P6 ; pas de perturbation de charge ; ≠ qualification industrielle.
