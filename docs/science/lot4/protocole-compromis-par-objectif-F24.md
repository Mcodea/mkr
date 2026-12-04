# Protocole pré-enregistré — compromis robustesse / performance par objectif de réglage (F24) — v1.0, 2026-12-04, AVANT le banc et l'analyseur

## Motif
F22 a mesuré le coût de D1 (IAE ×1,66 en médiane) pour l'objectif par défaut « équilibré » (Ms ≤ 1,7). L'utilisateur dispose de trois objectifs industriels simples (`recommend.OBJECTIVES` : robuste Ms ≤ 1,4 ; équilibré 1,7 ; performance 2,0). Le compromis robustesse/performance doit être **chiffré par objectif** sur la chaîne de production pour que le moteur puisse le présenter honnêtement (« choisir un objectif moins exigeant en connaissance du compromis », texte existant). Point de vigilance : la vérité « inapte » du programme est Ms vrai > 2,0, qui est **exactement la limite de l'objectif performance** : cet objectif n'a aucune marge de sécurité vis-à-vis du critère d'ineptie, sa sécurité n'est pas acquise par construction.

## Plan
Banc `run_f24.py` : chaîne de production **inchangée** (identique à `run_f19.py`, F21) mais l'étape de recommandation est répétée pour les trois objectifs sur le **même** modèle identifié (`fitness.assess(..., objective=…)` puis `guided_payload(..., objective)` puis `recommend.calculate`), plantes I1, I2, SNR {20, 50}, L {2, 3, 5, 8}, bruit blanc, indices **86000–86199** (3 200 cas, disjoints de toute étude précédente), politiques adoptées enregistrées, exécution par l'infrastructure de campagnes (16 lots, code épinglé, vérification avant analyse). Vérité : `truth3.inept` (Ms vrai > 2,0 ou instable) sur la plante vraie ; IAE d'un échelon de consigne unitaire sur la plante vraie (`rf.evaluate`).

## Critères (figés ; Clopper–Pearson bilatéral 95 % ; analyseur `analyze_f24.py`)
- **T1 (sécurité par objectif)** : pour chacun des trois objectifs, inaptes parmi les recommandations **robustes** (variation estimée disponible) : borne supérieure ≤ 1 % ; effectif minimal 367 sans inapte, sinon « non évaluable ». Verdict par objectif, **indépendant** (un objectif non démontré n'invalide pas les autres).
- **T2 (non-régression de l'objectif par défaut)** : l'objectif « équilibré » reproduit F21 sur des indices neufs : borne ≤ 1 % (c'est T1 pour « équilibré »).
- **T3 (coût, information, aucune règle d'adoption)** : par paire d'objectifs, rapport IAE médian (déciles 10/90) sur les cas où les deux sont recommandés et stables : performance/équilibré, équilibré/robuste ; part de refus par objectif ; part des cas où l'ordre attendu IAE(performance) ≤ IAE(équilibré) ≤ IAE(robuste) est respecté.
**Décisions préalables.** Un objectif dont T1 est « non satisfait » : analyse des cas, **aucun seuil ni limite d'objectif modifié** ; l'objectif reste disponible mais présenté avec la mention « sécurité non démontrée ≤ 1 % » (note moteur + écran) jusqu'à un nouveau protocole sur indices neufs. T3 alimente la notice et le guide (valeurs chiffrées du compromis), sans règle d'adoption.

## Limites
Synthétique, bruit blanc, I1/I2, SNR 20/50 ; IAE d'échelon de consigne seulement ; ≠ qualification industrielle.
