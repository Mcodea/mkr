# Résultats F36b-2 / F36c — confirmation sur données indépendantes

Protocole : `protocole-confirmation-F36b2-F36c.md` (commit antérieur à tout calcul sur ces indices). Runs GitHub Actions 47670275199 (f36bd, f36ca, f36cb) et 47697798824 (f36bc : relance par `workflow_dispatch` après un échec **d'infrastructure** — HTTP 502 de `gh` dans le job de fusion, vérification « skipped » — sans recalcul scientifique supplémentaire). Code épinglé 7fdd994 ; banc et analyse inchangés depuis F36b-1. Données : `donnees-recourse/f36b{c,d}.jsonl.gz`, `f36c{a,b}.jsonl.gz` ; chiffres : `resultats-confirmation-F36b2-F36c-<campagne>.json` ; preuves : `campagnes/preuves/f36{bc,bd,ca,cb}-*`. Synthétique uniquement.

## Intégrité
11 988 / 11 988 cas par campagne, 0 manquant, 0 doublon, 0 contradictoire, 0 plantage, 16 provenances conformes, contrôle de graine réussi. Recalcul de contrôle (10 clés par campagne) : **0 écart** sur les 40 cas (discret exact, flottants 1e-6).

## Lecture : recommandés / instables / inaptes (borne sup. CP 95 %) / pertes majeures ou instables / réglages sûrs de BASE perdus
Colonnes : robuste | équilibré | performance. Les bras **éligibles** sont C pour F36b-2 et B pour F36c ; les autres sont donnés à titre d'information (non éligibles par protocole).

**F36b-2, bruit blanc (98000)**

| Bras | robuste | équilibré | performance |
|---|---|---|---|
| BASE | 7323 / 0 / 1 (≤0.08 %) / 1 / 0⁄7322 | 7323 / 1 / 1 (≤0.08 %) / 1 / 0⁄7322 | 7323 / 1 / 15 (≤0.34 %) / 2 / 0⁄7308 |
| B | 7323 / 0 / 0 (≤0.05 %) / 0 / 0⁄7322 | 7323 / 0 / 1 (≤0.08 %) / 0 / 0⁄7322 | 7323 / 0 / 7 (≤0.20 %) / 1 / 0⁄7308 |
| C | 5789 / 0 / 0 (≤0.06 %) / 0 / 1534⁄7322 | 5789 / 0 / 0 (≤0.06 %) / 0 / 1534⁄7322 | 5789 / 0 / 2 (≤0.12 %) / 0 / 1533⁄7308 |

**F36b-2, AR(1) 0,9 (99000)**

| Bras | robuste | équilibré | performance |
|---|---|---|---|
| BASE | 4780 / 4 / 13 (≤0.46 %) / 10 / 0⁄4767 | 4780 / 5 / 21 (≤0.67 %) / 17 / 0⁄4759 | 4780 / 10 / 29 (≤0.87 %) / 21 / 0⁄4751 |
| B | 4778 / 0 / 0 (≤0.08 %) / 0 / 1⁄4767 | 4780 / 0 / 1 (≤0.12 %) / 0 / 0⁄4759 | 4780 / 0 / 2 (≤0.15 %) / 1 / 0⁄4751 |
| C | 3735 / 0 / 0 (≤0.10 %) / 0 / 1035⁄4767 | 3735 / 0 / 0 (≤0.10 %) / 0 / 1029⁄4759 | 3735 / 0 / 0 (≤0.10 %) / 0 / 1021⁄4751 |

**F36c, bruit blanc (100000)**

| Bras | robuste | équilibré | performance |
|---|---|---|---|
| BASE | 7251 / 0 / 0 (≤0.05 %) / 0 / 0⁄7251 | 7251 / 0 / 1 (≤0.08 %) / 0 / 0⁄7250 | 7251 / 0 / 20 (≤0.43 %) / 1 / 0⁄7231 |
| B | 7251 / 0 / 0 (≤0.05 %) / 0 / 0⁄7251 | 7251 / 0 / 0 (≤0.05 %) / 0 / 0⁄7250 | 7251 / 0 / 8 (≤0.22 %) / 0 / 0⁄7231 |
| C | 5713 / 0 / 0 (≤0.06 %) / 0 / 1538⁄7251 | 5713 / 0 / 0 (≤0.06 %) / 0 / 1537⁄7250 | 5714 / 0 / 2 (≤0.13 %) / 0 / 1536⁄7231 |

**F36c, AR(1) 0,9 (101000)**

| Bras | robuste | équilibré | performance |
|---|---|---|---|
| BASE | 4666 / 0 / 5 (≤0.25 %) / 1 / 0⁄4661 | 4666 / 1 / 9 (≤0.37 %) / 6 / 0⁄4657 | 4666 / 2 / 21 (≤0.69 %) / 10 / 0⁄4645 |
| B | 4665 / 0 / 0 (≤0.08 %) / 0 / 1⁄4661 | 4666 / 0 / 0 (≤0.08 %) / 0 / 0⁄4657 | 4666 / 0 / 1 (≤0.12 %) / 0 / 0⁄4645 |
| C | 3602 / 0 / 0 (≤0.10 %) / 0 / 1061⁄4661 | 3602 / 0 / 0 (≤0.10 %) / 0 / 1058⁄4657 | 3602 / 0 / 0 (≤0.10 %) / 0 / 1048⁄4645 |

## Verdict par critère (règle figée)
- **Chaîne actuelle (BASE) — défavorable, publiée** : sur les indices neufs de F36b-2, BASE produit des réglages instables (AR(1) : 4 robuste, 5 équilibré, 10 performance sur ≈ 4 780 recommandés ; blanc : 0, 1, 1 sur 7 323) et des pertes majeures (Ms > 2,5) : le critère S bloquant n'est **pas** satisfait par la chaîne actuelle, en bruit coloré **et** blanc.
- **K-C (F36b-2, éligible)** : S satisfait (0 instable sur les 4 objectifs-bruits), R satisfait (inaptes ≤ 2, borne ≤ 0,12 %, 0 perte majeure), P satisfait (réglages sûrs perdus : 20,8–21,0 % blanc ; 21,5–21,7 % AR(1) ≤ 25 %).
- **K-B (F36c, éligible)** : S satisfait (0 instable), R satisfait (performance : 8/7 251 blanc, 1/4 666 AR(1) inaptes, borne ≤ 0,22 %, **0 perte majeure**), P satisfait (réglages sûrs perdus : ≤ 1 sur ≈ 4 700–7 250). N (non-régression des familles prises en charge après intégration) **non évalué ici**.
- Règle de décision (§4 du protocole) : **B est le candidat retenu, sous réserve de N** ; C reste le repli (confirmé aussi). Aucune intégration n'est faite par ce document.

## Réserves et résultats défavorables
- Sur les données non éligibles de F36b-2, B (informationnel) montre **1 perte majeure stable (Ms > 2,5) en performance en blanc et 1 en AR(1)**, 0 instable ; sur F36c (éligible) 0. Cumulé sur les quatre jeux : 0 instable parmi ≈ 24 000 réglages B par objectif, 2 pertes majeures stables, quelques inaptes marginaux en performance (Ms de 2,0 à 2,5) — la performance reste l'objectif sans marge ; C ne montre aucune perte majeure sur les quatre jeux, au prix de ≈ 21 % d'abstentions (SOPDT à covariance non estimable).
- D1 (SOPDT/P2) : intervalle publié 28–46 % de couverture du vrai retard ; profil 83–97 %.
- Les cas non analysables (échecs d'essai) et abstentions ne sont pas modifiés par les candidats ; AR(1) : ≈ 59 % d'abstentions de la porte (comportement F35).
- Un échec d'infrastructure (502) a nécessité une relance ; les artefacts de f36bc proviennent de la relance (vérification et graine réussies, 16 provenances).

## Limites
Synthétique ; bruits blanc et AR(1) 0,9 ; trois familles de procédés ; ni boucle fermée, ni données physiques. L'absence d'instabilité observée sur ces jeux **ne démontre pas** une stabilité universelle ; les validations physiques restent nécessaires.
