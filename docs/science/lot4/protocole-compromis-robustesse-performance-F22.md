# Protocole pré-enregistré — compromis robustesse / performance de D1 (F22) — v1.0, 2026-12-04, AVANT le script d'analyse

## Motif
D1 (jugement sur l'ensemble de modèles, F20/F21) supprime les réglages inaptes (0/2 726) mais rend la boucle plus lente (F20 : constante de temps ×2,44 en médiane, en banc). La mesure en production n'a pas été enregistrée dans F21. Il faut **quantifier le prix** de la robustesse, sans le juger avec un seuil inventé : le moteur ne décide pas à la place de l'utilisateur, il doit pouvoir lui dire ce que coûte la robustesse (cahier des charges : performances dynamiques, préférences simples).

## Données (aucun nouveau calcul de chaîne)
`donnees-recourse/f21.jsonl.gz` (3 200 cas vérifiés, F21). Pour chaque cas où P0 et P1 sont tous deux recommandés et stables sur la **vraie** plante : IAE d'un échelon de consigne unitaire (`iae`, calculé par `truth.closed_loop` sur la plante vraie, même horizon pour P0 et P1, déjà dans les lignes) et temps de réponse nominal de P1 (`responseSeconds`).

## Mesures (toutes descriptives ; AUCUN critère d'adoption : D1 est déjà adopté sur la base de F20/F21, ce protocole mesure son coût)
- **M1** rapport IAE(P1)/IAE(P0) par cas : médiane, déciles 10/90, maximum, part > 2 et > 5 ; sur l'ensemble et par strate famille × SNR × longueur d'essai.
- **M2** même rapport **séparément** selon que le réglage P0 était inapte (Ms vrai > 2,0) ou non : le prix payé là où P0 était déjà sûr ≠ le prix payé là où P0 était dangereux.
- **M3** part des cas où IAE(P1) < IAE(P0) (D1 plus rapide), pour ne pas supposer la lenteur.
- **M4** distribution de `responseSeconds` de P1 rapporté au temps de réponse vrai non disponible : publiée en valeur absolue seulement (pas de rapport).
Tests de signe/ordre uniquement descriptifs (intervalle de confiance Clopper–Pearson 95 % des parts ; quantiles bruts).

## Décisions préalables
Quel que soit le résultat, D1 reste le défaut (sécurité d'abord, CLAUDE.md §3). Si le coût médian est fort (> ×2) dans les cellules où P0 était déjà sûr, une **piste de réduction** sera étudiée par un protocole distinct (par exemple dosage de la prudence selon l'étendue de l'ensemble de modèles) sur des données neuves ; aucune modification du moteur à partir de ce protocole seul. Le coût sera présenté à l'utilisateur (notice, guide) en termes simples.

## Limites
IAE d'échelon de consigne seulement (pas de rejet de perturbation de charge, pas de bruit de mesure ni d'effort de commande) ; synthétique, I1/I2, SNR 20/50, bruit blanc ; ≠ qualification industrielle.
