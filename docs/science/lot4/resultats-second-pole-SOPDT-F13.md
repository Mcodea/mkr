# Résultats — propagation de l'incertitude du second pôle SOPDT (F13) — 2026-12-02

Protocole : `protocole-second-pole-SOPDT-F13.md` (pré-enregistré avant le code). Banc `run_fitness11.py`, analyseur `analyze_fitness11.py`, données `donnees-recourse/f13.jsonl.gz`, chiffres `resultats-second-pole-SOPDT-F13.json`. 3 600 cas (P2/P3/P6 × SNR 20/50/200 × 400 indices 28000–28399), politiques **adoptées** inscrites dans 100 % des lignes, 0 plantage, 0 doublon, 3 336 cas analysables.

## Résultats (défavorables publiés)
| Critère | Résultat | Verdict |
|---|---|---|
| **C1** sécurité de D1 (recommandations SOPDT) | 3 inaptes / 750 (0,40 %) ; Clopper-Pearson bilatéral [0,08 % ; **1,16 %**] | **NON satisfait** (borne > 1 %) |
| **C2** inapte en D1 et pas en D0 | 0 | satisfait |
| C3 strate SE(τ2)/τ2 ≥ 0,3 | 3 cas seulement (0 inapte) ; strate < 0,3 : 329 cas | non informative (effectif) |
| C4 coût | 0 refus ajouté ; rapport médian des constantes de temps D1/D0 = 1,000 (750 appariés) | information |

**Adoption de D1 comme défaut : NON** (règle du protocole : C1 non satisfait). La quatrième erreur-type reste **disponible dans le moteur** (opt-in, trois clés = comportement historique) et testée (`test_second_pole.py`), mais l'application ne la transmet pas par défaut.

## Ce que les chiffres montrent (et ne montrent pas)
1. **D1 ≡ D0 sur 750/750 recommandations** : sur cette population la propagation de τ2 ne change aucune décision. Elle n'est donc ni démontrée utile ni démontrée nuisible ; **l'incertitude du second pôle reste non démontrée** car la population n'a produit que 3 cas à second pôle mal déterminé (SE/τ2 ≥ 0,3) : le moteur ne publie pas d'erreurs-types quand l'ajustement SOPDT est mal conditionné (avertissements bloquants).
2. **Les 3 inaptes sont tous des recommandations SANS incertitude quantifiée** (P2, SNR 20, indices 28043, 28071, 28139 ; Ms vrai 2,03–2,41 pour un objectif « équilibré » de 1,7) : **3/418 sans incertitude quantifiée contre 0/332 avec**. L'échec de C1 n'est donc pas imputable à l'omission de τ2 mais à la recommandation donnée **sans boîte d'incertitude** (note `uncertainty_not_quantified`). Résultat cohérent avec F9b (1 inapte SOPDT) : le défaut non démontré de la chaîne par défaut se situe dans ce chemin.
3. Le chemin de l'application (variation estimée automatiquement, F12/E3) donne 0/253 inaptes SOPDT (borne 1,45 %, effectif < 367 : non démontré à 1 %) ; il ne passe pas par ce chemin « sans incertitude ».

## Mesure prise (sans toucher au moteur ni aux critères)
Une recommandation n'est plus **présentée comme robuste** quand l'incertitude n'est pas quantifiée : `GuidedTuning.IsRobustnessEstablished` (Core) exige `UncertaintyQuantified` et l'absence d'échec d'estimation de la variation ; l'écran de réglage affiche alors « RÉGLAGE INDICATIF — robustesse NON établie » au lieu de « RÉGLAGE RECOMMANDÉ (théorique) » (test d'orchestration déterministe). Le moteur et ses seuils sont inchangés.

## Limites et suite
Synthétique, bruit blanc, P2/P3/P6 ; la sécurité des recommandations SOPDT sans incertitude quantifiée (≈ 0,7 %, borne supérieure ≈ 2 %) n'est pas démontrée ≤ 1 % ; une étude dédiée (population à second pôle mal déterminé, p. ex. poles proches, horizons courts) est à pré-enregistrer si l'on veut décider d'un refus ou d'une variation automatique pour ce chemin. ≠ qualification industrielle.
