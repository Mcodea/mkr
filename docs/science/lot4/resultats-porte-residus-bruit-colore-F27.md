# Résultats F27 — correction de Bartlett de la variance du test de corrélation des résidus (G2) — 2026-12-05

Protocole : `protocole-porte-residus-bruit-colore-F27.md` (+ addendum 1), pré-enregistré avant le banc (4dd84d2, 8ee6307 ; banc 02f8383). Critères figés non modifiés. Synthétique, non qualifié industriellement. Le moteur n'est pas modifié : G2 est un patch du banc.

## Exécution et intégrité
Run GitHub Actions 47440933466, code épinglé 02f8383, arbre `engine` 1578500e (inchangé), 16 lots. Artefact `camp-f27-02f8383b-final-run47440933466` (id 15904211430), SHA-256 `81ac3980…af2208` identique au condensat GitHub. `verify` : 3 600/3 600 cas distincts, 0 manquant, 0 doublon, 0 plantage, 16 provenances compatibles, politiques adoptées. Contrôle de graine : 0 cas (pas de graine locale). Reproductibilité : 10 cas tirés au hasard (graine 2712) recalculés, **0 écart**. 390 cas non analysables (erreur d'identification dans au moins un bruit) : publiés, hors critères. Analysables : 3 210.

## Résultats
| Critère | Résultat | Verdict |
|---|---|---|
| **S1** inaptes parmi les recommandations robustes P1, AR(1), G2 | **0/895, IC95 [0 ; 0,41 %]**, n ≥ 367 | **satisfait** |
| **S2** idem, bruit blanc, G2 | **0/3 040 [0 ; 0,12 %]** | **satisfait** |
| **S3** régressions appariées (P1 robuste non inapte sous G1, inapte sous G2) | **aucune** | **satisfait** |
| **C1** abstention AR(1) G1 → G2 | 2 603/3 210 (81,1 %) → **2 152/3 210 (67,0 %)** ; appariés : 451 abstenus G1 seulement, **0** G2 seulement ; McNemar exact p ≈ 3,4·10⁻¹³⁶ | **satisfait** |
| C1 abstention blanc G1 → G2 | 150 (4,7 %) → 149 (4,6 %) ; p = 1 | inchangé |
| C2 recommandations ajoutées par G2 | AR(1) : 383 robustes, 0 inapte ; blanc : 1, 0 inapte | information |

Référence G1 (P1 robustes inaptes) : AR(1) 0/512, blanc 0/3 039.

## Résultats défavorables / limites (publiés)
1. **Couverture encore faible en AR(1)** : 67 % d'abstentions sous G2 (contre 4,6 % en blanc). G2 ne rend que 451 des 2 603 abstentions de G1 (17 %) ; les autres motifs (`validation_rmse`, `parameter_bound`, `short_horizon`, queue d'intégrateur) restent à instruire.
2. **Inaptes parmi toutes les recommandations P0 de G2** (profil seul, sans D1 ni variation estimée) : blanc 22/3 046 (0,72 %), AR(1) 5/953 (0,52 %) — hors critères S1–S3, mais montre que la sécurité repose sur la chaîne P1 (robustesse estimée), pas sur la seule porte ; non qualifié.
3. Les bornes S1–S2 sont celles de la chaîne complète P1 en synthétique AR(1) 0,9 et blanc ; autres corrélations, familles non intégrateurs et bruits non gaussiens non couverts.
4. La formule de Bartlett est asymptotique et suppose un bruit AR(1) ; le résidu contient aussi une erreur de structure.

## Décision (règle préalable du protocole)
S1, S2, S3 et C1 satisfaits ⇒ **G2 est adopté sous réserve d'un protocole d'intégration distinct** (changement de `validation_gate.residuals_exceed_noise`, version du moteur, tests de non-régression, rejeu de non-régression sur campagnes existantes). **G1 reste la porte de production** tant que l'intégration n'est pas faite et validée. Aucun seuil (z₉₉, RMSE, retard 1) n'a été modifié.

Données : `donnees-recourse/f27.jsonl.gz` ; chiffres : `resultats-porte-residus-bruit-colore-F27.json`.
