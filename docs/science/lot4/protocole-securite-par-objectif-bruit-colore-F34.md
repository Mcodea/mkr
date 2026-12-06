# Protocole F34 — sécurité par objectif en bruit coloré AR(1) (indices neufs, état de production 1.3.0)

**Pré-enregistré avant tout code et avant tout résultat.**

## Motif
F24 puis F33 ont démontré la sécurité des trois objectifs (robuste Ms ≤ 1,4 ; équilibré 1,7 ; performance 2,0) **en bruit blanc seulement**. L'objectif « performance » est à la limite du critère d'ineptie (Ms vrai > 2,0) et n'a aucune marge ; le bruit coloré est la condition défavorable déjà identifiée (F25–F32 : couverture de la porte réduite, profil de bruit biaisé corrigé par K1). La sécurité par objectif en bruit coloré n'a jamais été mesurée : elle n'est pas démontrée.

## Plan
- Chaîne de production de `run_f19`, trois objectifs comme `run_f24.py` (réglage répété par objectif sur le même modèle identifié), **bruit AR(1) φ = 0,9** (comme F25), I1/I2 × SNR {20, 50, 200} × L {2, 3, 5, 8}, **indices neufs 93000–93199** (aucun indice antérieur ≥ 93000 ; 4 800 cas).
- Politiques : état de production 1.3.0 (Bartlett + K1 `marriott_pope`, `effective_dof`, résidus sensibles au bruit), enregistrées dans chaque ligne.
- Banc `run_f34.py` ; campagne GitHub Actions (manifeste `f34.json`, code et arbre `engine` épinglés, 16 lots) ; analyseur **inchangé** `analyze_f24.py` (T1–T3) ; contrôle : 10 clés recalculées localement.

## Critères
- **T1** par objectif (robuste, équilibré, performance) : inaptes parmi les recommandations robustes, borne supérieure de Clopper–Pearson 95 % ≤ 1 % ; effectif minimal 367 sans inapte, sinon « non évaluable ». Verdicts indépendants.
- **T2** : l'objectif équilibré tient T1.
- **T3** (information) : compromis IAE, ordre, refus par objectif, part de recommandations (couverture) par objectif.

## Règle de décision (figée)
T1 satisfait pour un objectif ⇒ sécurité démontrée en bruit AR(1) 0,9 (synthétique) pour cet objectif. T1 non satisfait ou non évaluable ⇒ analyse des cas inaptes ; **aucun seuil ni limite d'objectif modifié** ; l'objectif concerné est présenté avec la mention « sécurité non démontrée en bruit coloré » (note moteur + écran, texte FR/EN à valider) ; résultats publiés, y compris défavorables.

## Limites déclarées d'avance
Synthétique ; un seul coefficient AR(1) (0,9) ; I1/I2 seulement ; la couverture (part de recommandations) est attendue réduite en bruit coloré : une sécurité sur peu de cas est « non évaluable » plutôt que démontrée ; non qualifié industriellement.
