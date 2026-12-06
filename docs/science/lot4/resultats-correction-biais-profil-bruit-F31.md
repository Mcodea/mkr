# Résultats F31 — correction du biais du profil de bruit automatique (candidat K1, Marriott–Pope) — 2026-12-06

Protocole : `protocole-correction-biais-profil-bruit-F31.md` (+ addendum 1, avant exécution), pré-enregistré avant le code des bancs. Comparaison **appariée** K0 (estimateur historique) / K1 sur les mêmes 2 400 clés (indices neufs 92000–92099), bruit blanc et AR(1) 0,9 sur la même plante, politiques adoptées de F28 (Bartlett, porte 1.2.0). Synthétique, **non qualifié industriellement**.

## Exécution et intégrité
Run 47591509549, code épinglé 012df93, arbre `engine` 8e4d841, 16 lots par campagne. Artefacts `camp-f31a-012df93e-final-run…` (id 15964074431, SHA-256 `520f9d26…`) et `camp-f31b-…` (id 15964548586, SHA-256 `a9d7c397…`), identiques aux condensats GitHub. `verify` : 2 400/2 400 chacune, 0 manquant, 0 doublon, 0 plantage, 16 provenances, politique `noiseAutocorrelation` = `raw` (F31a) / `marriott_pope` (F31b) dans 100 % des lignes. Mêmes clés dans les deux campagnes. **Analysables dans les deux bras : 2 158/2 400 (89,9 %)** ; 242 cas (10,1 %) ne le sont pas (échecs d'identification avant la porte, comme en F30).

**Reproductibilité — écart à signaler** : 10 cas par campagne recalculés localement (graine 3113) : **0 différence discrète** (sélection, issues P0/P1, motifs de rejet : 20 cas × 2 bruits) mais **4 valeurs flottantes dépassent la tolérance 1e-6** (diagnostic d'autocorrélation des résidus de la famille IntegrateurInertie, bruit blanc ; écarts absolus 1,2e-8 à 6,4e-7, relatifs jusqu'à 1,7e-5). Les campagnes précédentes n'en avaient pas eu. Cause **non établie** (numpy 2.3.5 et scipy 1.17.0 identiques à l'exécuteur ; Python 3.13 local contre 3.12 sur l'exécuteur). Aucune décision n'en dépend sur l'échantillon, mais la reproductibilité numérique stricte à 1e-6 n'est pas démontrée pour ces valeurs (`campagnes/preuves/f31-recalcul-cles.json`).

## Résultats (2 158 cas appariés)
| Critère | K0 | K1 | Verdict |
|---|---|---|---|
| **K-C** couverture AR(1) (recommandations P0) | 28,8 % (621) | **48,1 % (1 039)** | **gain 19,4 points ≥ 10 : satisfait** |
| Couverture bruit blanc | 94,9 % | 95,1 % | +0,2 point |
| **K-S1** AR(1), P1-robuste inaptes | 0/577 [0 ; 0,64 %] | **0/958 [0 ; 0,38 %]** | **satisfait** (n ≥ 367, borne ≤ 1 %) |
| **K-S2** blanc, P1-robuste inaptes | 0/2 042 [0 ; 0,18 %] | **0/2 047 [0 ; 0,18 %]** | **satisfait** |
| **K-S3** cas nouvellement acceptés (K1 oui, K0 non), P1-robuste inaptes | | 0 sur 380 (AR(1)) et 0 sur 5 (blanc) | satisfait |
| **K-N** recommandations perdues | | 0 | satisfait |

**Règle d'adoption (K-C ET K-S1 ET K-S2) : satisfaite.**

## Défavorable et limites (à ne pas masquer)
- **P0 seul** (sans la chaîne de recours P1) : inaptes parmi les recommandations émises : blanc 16/2 047 [0,45 ; 1,27 %] (K0) → **19/2 052 [0,56 ; 1,44 %]** (K1) ; AR(1) 3/621 [0,10 ; 1,41 %] → 6/1 039 [0,21 ; 1,25 %]. La borne P0 seule dépasse 1 % dans les deux cas (comme déjà avec K0) : **la sécurité continue de reposer sur la chaîne P1**, pas sur la porte seule. Parmi les cas nouvellement acceptés, 3 inaptes P0 en AR(1) (I2/L2/SNR 20 : 92028, 92056 ; I2/L2/SNR 50 : 92001) et 3 en blanc (I2/L2/SNR 50 : 92020, 92061 ; I2/L3/SNR 50 : 92025) ; **tous écartés par la chaîne P1 (0 inapte P1-robuste)**.
- **Mise à la borne** : en AR(1), le profil corrigé atteint la borne 0,999 dans 235 cas sur 2 158 (10,9 %) ; la variance de Bartlett 1/(1 − ρ²) rend alors le test des résidus presque vacuant pour ces cas. Les critères de sécurité (0 inapte P1-robuste) sont néanmoins satisfaits, mais **cette mise à la borne est un risque de conception, pas une propriété démontrée sûre** hors des conditions testées.
- Couverture AR(1) encore de 48,1 % (la moitié des cas) ; médiane du profil K1 0,87 pour un vrai coefficient de 0,9 (K0 : 0,69 ; blanc K0 −0,05, K1 0,00).
- Synthétique ; un seul coefficient d'autocorrélation (0,9), I1/I2 uniquement ; plateaux de 20 points fixés par le banc ; 10,1 % de cas non analysables.

## Décision
Les critères pré-enregistrés étant satisfaits, **K1 est retenu pour intégration**. Conformément au protocole, **aucune annonce d'adoption avant la non-régression** : intégration (`validation_gate` 1.3.0, défaut `marriott_pope`, historique conservé), tests, puis rejeu de non-régression sous la nouvelle porte (F23 SOPDT, F25/F28 intégrateurs) par un **nouveau protocole**. Si la non-régression échoue, le défaut est rétabli à `raw`.

## Addendum (2026-12-06) — instruction de l'écart flottant du recalcul
Les écarts se concentrent **tous** sur la famille `IntegrateurInertie` (ajustement non linéaire `least_squares`, IPDT, ftol = xtol = gtol = 1e-10, `max_nfev` = 200) : 26 différences flottantes (F31a) et 45 (F31b) sur 20 cas × 2 bruits, dont les plus grandes sont `validationResidualLagOne` 6,4e-7 (I2/L2/SNR50/92003, blanc) et 3,6e-8 (I1/L2/SNR200/92095, blanc) ; aucune différence ailleurs, aucune différence discrète.
**Expérience (même machine, mêmes clés, même code, seul le noyau BLAS change par `OPENBLAS_CORETYPE`)** : `validationResidualLagOne` de 92003 = 0,067492256 (Haswell), 0,067492258 (Sandybridge), 0,067492259 (Prescott), 0,067492258 (noyau par défaut) ; de 92095 = 0,00207017 (3 noyaux) contre 0,00207019 (défaut) ; `validationRmse` varie à 1e-10 près. Le résultat de l'ajustement dépend donc **démontrément** du noyau numérique (jeu d'instructions) à 1e-9–1e-8 ; l'écart de 6,4e-7 observé entre l'exécuteur et le poste local n'est **pas reproduit** par ces variantes locales (étendue locale 2,6e-9) : l'hypothèse la plus économe est un optimum plat de l'IPDT amplifiant des différences d'arrondi propres à la plateforme (processeur, BLAS, Python 3.12 / 3.13), mais l'amplification de 6,4e-7 n'est pas démontrée. Conséquences : (1) la reproductibilité à 1e-6 n'est pas garantie entre plateformes pour les diagnostics d'`IntegrateurInertie` ; (2) aucune décision du recalcul (sélection, issues, motifs) n'a changé, et le recalcul des 30 cas de F32 ne montre aucun écart ; (3) le contrôle de reproductibilité des campagnes ne s'applique aux flottants qu'à 1e-6 relatif/absolu : un cas dont une décision dépendrait d'un seuil à moins de 1e-6 de sa valeur ne serait pas garanti identique d'une plateforme à l'autre (non observé, non exclu). Aucun critère n'est modifié.
