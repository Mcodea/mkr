# Protocole F36a — instruction des cas inaptes de F35 (diagnostic par contre-factuels, exploratoire)

**Pré-enregistré avant exécution.** Ce protocole est **diagnostique** : il ne porte aucun critère d'adoption et ne modifie aucun seuil. Il sert à établir par démonstration (et non par hypothèse) les mécanismes des inaptitudes de F35 avant de concevoir des corrections (F36b, protocole de confirmation distinct, indices neufs).

## Objet
Les 18 cas inaptes de F35 (5 en bruit blanc, P6 ; 13 en AR(1) 0,9, P2/P3/P6) — dont des boucles instables (95136 performance, 95069 équilibré) et des Ms de 5 à 40 — sont reconstitués individuellement (`diag_f35.py` : vérité, modèle retenu, boîte d'incertitude, réglage par objectif, comportement sur le procédé vrai).

## Contre-factuels (par cas, procédé vrai conservé)
Pour chaque cas, avec **8 graines de bruit** indépendantes par variante (graines dérivées de la clé du cas, de la variante et du numéro de répétition) :
- **V1 blanc** : bruit blanc, même σ, même plan d'essai ;
- **V2 AR(1)** : bruit AR(1) 0,9, même σ, même plan d'essai (distribution de référence du cas) ;
- **V3 quasi sans bruit** : bruit blanc à SNR 5 000 : isole l'erreur **structurelle** (famille du modèle, méthode de réglage, évaluation de la robustesse) de l'erreur d'estimation due au bruit ;
- **V4 essai ×3** : AR(1) 0,9, durée de la réponse post-échelon ×3 : effet de la durée d'acquisition.
Chaîne : celle de production (identique à `run_f35`), trois objectifs, état 1.3.0 ; sorties par répétition : sélection, issue (abstention/refus/recommandé), pour chaque objectif : stabilité et Ms vrais du réglage recommandé.

## Lecture (règle de démonstration figée)
- **Structurelle** (méthode/modèle) : si, en V3, au moins une répétition recommandée est inapte pour un objectif donné.
- **Due au bruit** : inaptes en V1/V2 mais aucun en V3 ; **due à l'autocorrélation** : taux d'inaptes V2 > V1 de façon non expliquée par le hasard (comparaison des effectifs avec bornes de Clopper–Pearson) ; **durée** : taux V4 < V2.
- Les taux par cas ne sont que descriptifs (8 répétitions) ; les conclusions portent sur le **motif commun** à l'ensemble des cas (agrégé par famille de procédé) et sont confirmées par F36b sur indices neufs avant toute intégration.

## Limites
Exploratoire ; 18 procédés choisis **parce qu'ils ont échoué** (biais de sélection : les taux d'inaptes par cas surestiment le taux de la population) ; aucune conclusion de population n'est tirée ici.
