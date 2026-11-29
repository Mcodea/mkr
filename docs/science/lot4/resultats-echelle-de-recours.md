# Résultats de l'étude du wrapper de recours (ADR 0011) — 2026-11-29

Protocole **figé avant exécution** : `protocole-echelle-de-recours.md` v1.0 (commit dfc7b3a, avant le code du wrapper). Wrapper : `engine/tuning_recourse.py` 0.1.0 (commit be6f0a9, figé avant exécution). Aucun critère ni aucune règle n'a été modifié après l'exécution. **Données synthétiques ; une réussite ou un échec ici n'est pas une qualification industrielle indépendante.**

## Décision
**L'échelle de recours n'est PAS intégrée. L'algorithme de référence (`recommend.py` 1.2.0) est conservé.** Critères H1 (récupération) et H7 (robustesse à la définition) non satisfaits ; H2, H3, H4, H5, H6 satisfaits. Selon la règle d'intégration du protocole (§5), un seul critère non satisfait suffit à ne pas intégrer.

## Calibration (3 500 cas, indices 2000–2099, seule utilisation : M_adm)
2 849 cas identifiés (651 échecs d'identification, enregistrés, identiques pour les deux bras). Règle figée : plus grande valeur de la grille dont la borne supérieure de Clopper-Pearson (95 %) du risque « recommandation inapte parmi tous les cas » ≤ 2,5 %. M = 1,5 : borne 1,83 % ; M = 1,6 : 2,66 % (rejeté). **M_adm = 1,5**, couverture de calibration 94,5 %. Table complète dans `donnees-recourse/resultats.json`.

## Validation indépendante (8 400 cas, indices 3000–3239, 7 familles × 5 SNR)
6 854 cas identifiés ; **1 546 échecs d'identification (18,4 %)**, identiques pour A et le wrapper (le wrapper agit après l'identification et n'y peut rien ; concentrés au SNR 10). A émet une recommandation dans les 6 854 cas (population U) ; le A reconstruit par le wrapper est identique à l'appel de référence dans 100 % des cas. Réglage **inapte** (primaire) : instable par l'une des deux méthodes (simulation échantillonnée, Nyquist ; désaccord = inapte) ou Ms vrai > 2,0.

| Critère | Résultat | Seuil | Verdict |
|---|---|---|---|
| **H1 récupération** | 127 / 269 = **47,2 %**, IC 95 % [41,1 ; 53,4] | borne inférieure ≥ 50 % | **ÉCHEC** (évaluable : 269 ≥ 30 inaptes) |
| H2 non-infériorité (risque W − A, tous cas) | −0,0249, IC [−0,0286 ; −0,0212] | borne supérieure ≤ 0,01 | satisfait |
| H3 risque absolu | W : 1,43 % [1,16 ; 1,74] sur tous les cas ; 1,52 % [1,24 ; 1,85] parmi les 6 440 émises (A : 3,92 % [3,48 ; 4,41]) | borne supérieure ≤ 5 % | satisfait (seuil 1 % : **non** atteint, présenté à part) |
| H4 couverture | W 93,96 % vs A 100 % ; différence −6,04 pts, IC [−6,61 ; −5,47] | borne inférieure ≥ −10 pts | satisfait |
| H4 précision des abstentions | 10,6 % [7,8 ; 14,0] des 414 abstentions portaient sur un A inapte, contre un taux de base de 3,9 % | borne inférieure > taux de base | satisfait (les abstentions sont informatives, pas aléatoires) |
| H5 efficacité η (cas où A et W sont aptes, n = 6 215) | médiane η : A 0,998 ; W 1,000 ; différence +0,0025, IC [0,000 ; 0,005] | borne inférieure ≥ −0,10 | satisfait |
| H6 pas de régression par famille | aucune famille où le risque de W dépasse celui de A de plus de 0,01 | | satisfait |
| **H7 sensibilité** | Ms > 1,7 : récupération borne inf. 58,2 % (609 inaptes) → passe ; Ms > 2,5 : 20,5 % (170 inaptes) → échec ; Ms > 3,0 : 9,8 % (136 inaptes) → échec | primaire + ≥ 2 des 3 | **ÉCHEC** (1 seule définition de sensibilité sur 3) |

Quantification séparée (primaire) : **récupérations 127** ; **échecs de récupération 142** (98 réglages encore inaptes après passage à B, 44 abstentions sur des cas inaptes de A — une abstention n'est jamais une récupération) ; **régressions : 0** (aucun réglage apte de A devenu inapte) ; **pertes de disponibilité : 370** (A apte, wrapper s'abstient) ; **recommandations inaptes émises par le wrapper : 98** ; abstentions 414 ; étapes : 345 conservées (A), **6 095 « plus robuste » (B)**, 414 abstentions.

## Résultats par famille et condition (sans moyenne qui masque)
| Famille | cas | risque A | risque W | inaptes A | récupération | abstentions | couverture W |
|---|---|---|---|---|---|---|---|
| P1 FOPDT | 994 | 0,5 % | 0,2 % | 5 | 20 % | 17 | 98,3 % |
| P2 SOPDT | 1 003 | 0 % | 0 % | 0 | — | 10 | 99,0 % |
| P3 chaîne de retards | 1 023 | 0 % | 0 % | 0 | — | 1 | 99,9 % |
| P4 bruit coloré + dérive | 998 | 4,2 % | 1,5 % | 42 | **19 %** | 162 | **83,8 %** |
| **P5 Hammerstein** | 878 | **25,2 %** | 9,2 % | **221** | **53 %** | 89 | 89,9 % |
| P6 réponse inverse | 991 | 0,1 % | 0 % | 1 | 100 % (1/1) | 2 | 99,8 % |
| P7 dérive de gain | 967 | 0 % | 0 % | 0 | — | **133** | **86,2 %** |

Par SNR (10 / 20 / 50 / 200 / 1000) : récupération 11 % / 33 % / 51 % / 59 % / 56 % ; abstentions 142 / 211 / 48 / 7 / 6. **Les inaptes de A sont concentrés dans P5 (221 sur 269, 82 %)** : la conclusion globale est donc surtout une conclusion sur la non-linéarité de type Hammerstein ; sur P4 (bruit coloré et dérive) la récupération n'est que de 19 % ; P7 (gain qui dérive) produit 133 abstentions pour 0 inapte de A (coût de disponibilité sans bénéfice mesurable).

**Population « porte de validation franchie » (déploiement réel, analyse secondaire)** : 2 175 cas ; A inapte dans **4 cas (0,18 %)**, 1 récupération, 33 abstentions. **Le bénéfice en déploiement ne peut donc pas être démontré** : la porte actuelle laisse déjà passer très peu de réglages inaptes ; l'essentiel du risque de A se trouve parmi les modèles que la porte refuse (265 inaptes sur 4 679). Le wrapper ne doit en aucun cas contourner la porte de validation (NC-02).

## Coût de performance (cas où A et W sont tous deux aptes ; rapport W / A, médiane [P10 ; P90])
IAE de consigne **1,37** [1,28 ; 1,52] ; **ITAE 2,08** [1,47 ; 2,79] ; temps d'établissement **1,39** [1,00 ; 2,22] ; IAE de rejet de perturbation de charge **1,47** [1,37 ; 1,57] ; pic de commande 0,81 ; variation totale de la commande 0,66. Le réglage « plus robuste » est donc **nettement plus lent** (environ +40 à +50 % sur l'IAE) tout en restant efficace par rapport à la frontière à Ms égal (η ≈ 1) : H5 mesure l'efficacité à robustesse égale, **pas** le coût absolu, qui est ici réel et doit figurer dans toute décision. Condition à actionneur limité : mêmes ordres de grandeur, **aucun** réglage apte rendu instable par la saturation ni pour A ni pour W (0 et 0).

## Constats et corrections de la mise en œuvre (déclarés, aucun n'a modifié les critères)
1. **Cas P7 plantés** (import `plants` manquant dans `evaluate.py`, jamais exécuté auparavant) : lignes en erreur retirées et rejouées après correction d'une ligne ; aucune règle du wrapper touchée.
2. **η v1 erroné** : la grille de référence comptait des boucles instables à Ms faible (η médian 1,3 %, absurde). Détecté avant toute conclusion sur H5, corrigé par un masque de stabilité (gain de boucle < 1 aux traversées de −180°) validé contre le critère de Nyquist (`test_truth2.py`), η recalculé pour tous les cas (`recompute_eta.py`, champ `eta_v1_unstable_frontier` conservé).
3. **Défaut du moteur de référence (F-REC-1)** : dans `recommend._sampled_worst`, `worst_peak_sensitivity` reçoit `abs(k)` avec un `kp` de signe du gain ; pour un gain négatif le Ms échantillonné est calculé en boucle de signe inversé (1,135 au lieu de 1,660 sur un cas de test). Aucun effet observé sur les résultats de vérité (taux d'inaptes A identique pour gain < 0 et > 0 : 0,8 % / 0,8 % hors P5 ; 25,7 % / 24,7 % pour P5), car le contrôle continu domine ; **non corrigé ici** pour ne pas modifier la référence pendant l'étude. À corriger séparément, avec test, dans une tranche dédiée. Le wrapper évalue avec les bons signes (test de symétrie).
4. **Temps de calcul du wrapper** : médiane 2,25 s, maximum 13,4 s par cas (A + B + ensemble de modèles) : acceptable hors ligne, à surveiller avant toute intégration interactive (leçon arx 1.3.0).
5. Bras C (modèle alternatif SOPDT) : **non évalué** (temps de calcul) ; l'étape reste non démontrée.
6. 18,4 % d'échecs d'identification (surtout au SNR 10) : hors périmètre du wrapper, rapportés.

## Analyse exploratoire (post-hoc, NON prévue au protocole, sans effet sur la décision)
Le wrapper avec M_adm = 1,5 choisit B dans 89 % des cas : il se comporte presque comme « toujours le réglage robuste ». Le bras « toujours B » (même modèle, objectif robuste, aucune abstention) récupère 160 / 269 = **59,5 %** [53,3 ; 65,4] des inaptes de A pour Ms > 2,0 (74,2 % pour 1,7 ; 41,2 % pour 2,5 ; 28,7 % pour 3,0), risque 1,59 %, zéro régression, mais au même coût de performance (+40 à +50 % d'IAE) pour **tous** les cas, dont 96 % où A était apte. Ce résultat **n'autorise pas** d'adopter « toujours B » : il n'était pas pré-enregistré ; c'est une hypothèse pour une étude future pré-enregistrée (la question utile serait un objectif de conception plus prudent conditionné par un indicateur *observable* de non-linéarité ou de dérive, avec critère de lenteur explicite). Il n'invalide pas l'échec de H1 du wrapper.

## Limites
Synthétique ; la population est conçue (5 niveaux de bruit, 7 familles dont P5 qui domine les inaptes) ; M_lim = 2,0 conventionnel ; les coins/échantillons estiment le pire cas sans le garantir ; la comparaison porte sur FOPDT/PI uniquement ; aucune validation sur procédé réel, aucune qualification industrielle ; sources S02 et S05 indisponibles (non nécessaires à cette étude). L'échec de H1 est un résultat négatif publié, pas une décision sur le principe de l'échelle de recours.

## Reproduction
`python tests/reference/validation_study/recourse/run_recourse.py --set calibration|validation --out …` ; `recompute_eta.py` ; `analyze_recourse.py --calibration … --validation … --out …` ; `explore_recourse.py` ; tests `test_truth2.py`, `test_equivalence.py`, `engine/test_tuning_recourse.py`. Données détaillées compressées : `docs/science/lot4/donnees-recourse/` (une ligne JSON par cas, graines déterministes).
