# Protocole F33 — rejeu de F24 (sécurité et compromis par objectif) sous l'état de production `validation_gate` 1.3.0

**Pré-enregistré avant tout code et avant tout résultat.**

## Motif
F24 (`resultats-compromis-par-objectif-F24.md`) a démontré la sécurité des trois objectifs (T1 : 0/2 709, 0/2 733, 0/2 733 ; bornes ≈ 0,14 %) sous la porte d'alors (variance de Fisher, profil de bruit historique). Depuis, la porte de production a changé deux fois : variance de Bartlett (F28, 1.2.0) puis profil de bruit corrigé K1 (F32, 1.3.0). F28/F31/F32 n'ont pas rejoué la sécurité **par objectif** ; les objectifs « performance » (Ms ≤ 2,0 = limite de l'ineptie) n'ont aucune marge. La revendication de sécurité par objectif présentée à l'utilisateur doit être vérifiée sur l'état de production courant.

## Plan
- Même banc que F24 (`run_f24.py`, chaîne de production `run_f19`, trois objectifs), mêmes cellules (I1/I2 × SNR {20, 50} × L {2, 3, 5, 8}, bruit blanc) et **mêmes indices 86000–86199** (3 200 cas ; clés identiques à F24, vérifiées par empreinte) ; seules changent les politiques : **état de production 1.3.0** (Bartlett + K1 `marriott_pope`, `effective_dof`, résidus sensibles au bruit), enregistrées dans chaque ligne.
- Banc : `run_f33.py` (importe `run_f24`, installe `run_f31_common.install("marriott_pope")`). Campagne : manifeste `f33.json` (code épinglé, arbre `engine` exigé, 16 lots), analyseur **inchangé** `analyze_f24.py`.
- Reproductibilité : 10 clés recalculées localement, comparaison (discret exact, flottants 1e-6 ; l'écart connu d'`IntegrateurInertie` selon la plateforme, documenté en addendum F31, est signalé s'il se reproduit, sans être masqué).

## Critères (ceux de F24, inchangés)
- **T1** par objectif (robuste, équilibré, performance) : inaptes parmi les recommandations robustes, borne supérieure de Clopper–Pearson 95 % ≤ 1 % ; effectif minimal 367 sans inapte, sinon « non évaluable » ; verdicts indépendants.
- **T2** : l'objectif équilibré tient T1.
- **T3** (information) : rapports IAE par paire d'objectifs, ordre attendu, refus par objectif ; comparaison clé par clé avec F24 (issues différentes, nouvelles recommandations, inaptes parmi elles).

## Règle de décision (figée)
Tous les T1 satisfaits ⇒ la sécurité par objectif est confirmée sous 1.3.0 (documentation inchangée). Un T1 non satisfait ou non évaluable ⇒ analyse des cas ; **aucun seuil ni limite d'objectif modifié** ; l'objectif concerné est présenté avec la mention « sécurité non démontrée ≤ 1 % » jusqu'à un protocole distinct sur indices neufs ; résultats publiés.

## Limites déclarées d'avance
Synthétique, bruit blanc uniquement (le bruit coloré par objectif n'est pas couvert) ; mêmes indices que F24 (rejeu, pas de données neuves : la confirmation sur indices neufs reste à faire si un T1 est limite) ; non qualifié industriellement.
