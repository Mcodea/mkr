# Résultats F30 — motifs des abstentions résiduelles en bruit coloré sous la porte 1.2.0 — 2026-12-06

Protocole : `protocole-motifs-abstention-residuels-F30.md`, pré-enregistré avant le banc (commit b41a3a7 pour le code ; protocole et règle de décision antérieurs). Descriptif : aucun seuil, aucune politique, aucune chaîne modifiés. Synthétique (I1/I2, AR(1) 0,9 gaussien), **non qualifié industriellement**.

## Exécution et intégrité
Run 47586356629 (GitHub Actions, code épinglé b41a3a7, arbre `engine` ec3ec36e, 16 lots). Artefact `camp-f30-b41a3a78-final-run47586356629` (id 15960279124, SHA-256 `56a5bac5…` identique au condensat GitHub). `verify` : 1 200/1 200 cas, 0 manquant, 0 doublon, 0 plantage, 16 provenances conformes, politique `bartlett` dans 100 % des lignes. Contrôle de graine : 0 cas (pas de graine locale). **Reproductibilité** : 10 cas (graine 3013) recalculés localement, **0 écart** (`campagnes/preuves/f30-recalcul-*.json*`). Données : `donnees-recourse/f30.jsonl.gz` ; chiffres : `resultats-motifs-abstention-residuels-F30.json`.

**Défavorable à signaler** : 135 cas sur 1 200 (11,3 %) ne sont pas analysables car l'identification d'un des deux bruits a échoué avant la porte (événements par bras : `fit_baseline` 95, `fit_response` 57, sur les deux bruits ; un cas peut échouer dans les deux bras) ; les critères sont évalués sur 1 065 cas à deux bras complets. La cause de ces échecs n'est pas instruite ici.

## Résultats (1 065 cas analysables)
| Critère | Résultat |
|---|---|
| **B1** abstention blanc | 49/1 065 = 4,6 % [3,4 ; 6,0 %] |
| **B1** abstention AR(1) 0,9 | **728/1 065 = 68,4 % [65,5 ; 71,1 %]** (684 abstenus en AR(1) et non en blanc, 5 l'inverse) |
| **B2** motifs présents parmi les 728 abstentions AR(1) | `validation_residuals` 685 (94,1 %), `validation_rmse` 622 (85,4 %), les deux 586 ; ni l'un ni l'autre 7 |
| **B2** motif **seul bloquant** (le retirer laisserait une famille acceptée) | `validation_residuals` **326 (44,8 %)**, `validation_rmse` 121 (16,6 %), `fit_integrator_tail_incompatible` 67 (9,2 %), `parameter_bound` 22 (3,0 %), `short_horizon` 16 (2,2 %), `integrator_validation_tail` 8 (1,1 %), `fast_pole_resolution` 0 |
| **B3** cellules (famille × SNR × L) à abstention ≥ 90 % | **aucune** (24 cellules ; l'abstention AR(1) est de 66–71 % partout : L 2/3/5/8 → 70/66/71/66 %, SNR 20/50/200 → 69/69/68 %, I1 68 %, I2 69 %) |
| **B4** inaptes parmi les recommandations émises en AR(1) | P0 seul : **2/302 [0,08 ; 2,4 %]** ; P1-robuste : **0/278 [0 ; 1,32 %]** (effectif < 367 : borne ≤ 1 % **non démontrée**) |

## Application de la règle de décision préalable
1. Aucun motif n'est seul bloquant dans > 50 % des abstentions : `validation_residuals` en approche mais à **44,8 %** (< 50 %). La règle ne déclenche donc pas de protocole de correction de ce motif.
2. Aucune cellule n'atteint 90 % : l'abstention n'est pas concentrée sur des essais courts à faible SNR ; la règle « données insuffisantes » ne s'applique pas. L'abstention est **uniforme** en L et en SNR, ce qui ne ressemble pas à un manque d'information.
3. Conclusion de la règle : **l'écart est publié sans suite de correction automatique**. L'absence de couverture reste « absence de preuve », pas une incompatibilité démontrée.

## Observation exploratoire (post hoc, non pré-enregistrée ; hypothèse, pas résultat)
- `validation_residuals` reste présent dans 94 % des abstentions et le ratio de l'autocorrélation observée à son seuil est de **5,5 (P10–P90 3,6–7,4)** sur les cas abstenus en AR(1) et non en blanc : l'écart est large, et non une marginale que la variance de Bartlett aurait pu absorber.
- Le **profil de bruit automatique** (40 échantillons de ligne de base) estime l'autocorrélation retard 1 du bruit à une médiane de **0,69 [P10–P90 0,50–0,80]** en AR(1) 0,9, contre −0,05 en blanc : un biais d'environ −0,2 en AR(1) (le biais attendu d'un estimateur sur 40 points est plus faible, de l'ordre de −0,09). La porte est donc comparée à un bruit sous-estimé.
- **Hypothèse à tester par un protocole distinct** (indices neufs ≥ 92000, correction justifiée par référence — estimateur d'autocorrélation corrigé du biais sur petit échantillon, ligne de base plus longue —, critères de couverture **et** de sécurité ≤ 1 % avec n ≥ 367, sans assouplir de seuil). **Non adoptée, non testée ici.**

## Limites
Synthétique ; une seule intensité d'autocorrélation (0,9) ; I1/I2 ; ligne de base fixe de 40 échantillons dans le banc (les données réelles varient) ; 11,3 % de cas non analysables ; la sécurité des recommandations P1 en AR(1) reste non démontrée (borne 1,32 % pour n = 278) ; ≠ qualification industrielle.
