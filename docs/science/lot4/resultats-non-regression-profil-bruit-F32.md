# Résultats F32 — non-régression de la correction K1 du profil de bruit

Protocole : `protocole-non-regression-profil-bruit-F32.md` (commit cd85974, antérieur à tout code). Run GitHub Actions 47598584948 ; code épinglé b4992cc, arbre `engine` vérifié. Chiffres : `resultats-non-regression-profil-bruit-F32.json` ; données : `donnees-recourse/f32{a,b,c}.jsonl.gz` ; preuves : `campagnes/preuves/f32*`.

## Intégrité
- Exhaustivité : 5 994 / 4 800 / 3 200 cas, 0 doublon, 0 plantage, 16 provenances conformes par campagne, contrôle de graine (vide) réussi.
- Recalcul de contrôle : 10 clés tirées au hasard par campagne, recalculées localement avec `--keys` : **0 écart** (discret exact, flottants 1e-6) sur les 30 cas.
- Politiques enregistrées dans chaque ligne : `noiseAutocorrelation = marriott_pope`, Bartlett, porte 1.2.0.

## Critères pré-enregistrés (ceux des protocoles d'origine)
| Campagne (origine) | Critère | Résultat K1 | Référence sans K1 | Verdict |
|---|---|---|---|---|
| F32a (F23/F29a, SOPDT) | S1 SOPDT robustes inaptes, borne ≤ 1 % | 1/1 130 [0,002 ; 0,49 %] | 1/1 090 | satisfait |
| | S2 toutes familles | 1/3 636 [0,0007 ; 0,15 %] | 1/3 563 | satisfait |
| | S3 P1 inapte et P0 non | aucun cas | aucun | satisfait |
| F32b (F25/F29b, intégrateurs AR(1)) | R1 | 0/2 111 [0 ; 0,175 %] | 0/1 328 [0 ; 0,28 %] | satisfait |
| | R2 | aucun cas | aucun | satisfait |
| F32c (F21/F28a, intégrateurs blanc) | R1 | 0/2 740 [0 ; 0,135 %] | 0/2 727 | satisfait |
| | R2 | aucun cas | aucun | satisfait |

Le seul inapte de F32a est le cas P6/L3/SNR20/85001 (Ms 2,22), déjà inapte en F23 et F29a, où P0 l'est aussi : strate à surveiller, inchangée.

## Informations (non critères)
- Issues différentes de F29a / F29b / F28a (mêmes clés) : **88/5 994**, **958/4 800**, **17/3 200**. Dans F32b, K1 transforme surtout des abstentions en recommandations (766), 117 en refus et 49 en refus de réglage ; 13 + 9 refus deviennent recommandations. Recommandations P1 robustes : 2 111 (F29b : 1 328).
- Aucune recommandation robuste de P1 n'est inapte dans les trois campagnes (0 nouveau cas accepté inapte).
- P0 seul (sans la chaîne P1) : F32a 3/3 637 (0,08 %) ; F32b 12/2 294 (0,52 %) ; F32c 45/2 741 (1,64 %, déjà présent en F28a) : la sécurité reste portée par la chaîne P1, comme avant K1.

## Limites et résultats défavorables
- Cas non analysables (échecs d'identification) : 459, 123 et 336, **identiques** à F29a/F29b/F28a : K1 ne les change pas ; cause instruite ci-dessous (refus d'essai, non échec d'identification).
- Synthétique uniquement ; bruit blanc et AR(1) 0,9 ; aucune donnée physique. Non qualifié industriellement.
- Réserves de F31 inchangées : mise à la borne 0,999 du profil dans 10,9 % des cas AR(1) ; couverture AR(1) 48 % ; écart flottant du recalcul de F31 instruit (addendum F31 : `IntegrateurInertie`, dépendance au noyau BLAS ; amplitude de l'exécuteur non reproduite) — **le recalcul de F32 ne montre aucun écart**.
- F1/F2/F4–F7 et les campagnes FOPDT ne sont pas rejouées sous 1.2.0/K1.

## Décision (règle figée avant résultats)
Les trois jeux de critères sont satisfaits ⇒ **K1 est adopté par défaut** : `validation_gate` 1.3.0, `NOISE_AUTOCORRELATION = "marriott_pope"`, historique `raw` conservé par `legacy_policies`.

## Instruction des cas non analysables (459 / 123 / 336, inchangés par K1)
Tous sont des **refus d'essai par le moteur avant toute identification** (`identification_error`), sans rapport avec la porte ni avec K1 :
- `fit_baseline` (F32a 454 ; F32c 272 ; F32b 3) : la ligne de base d'un des deux essais s'écarte de sa moyenne de plus de la tolérance de sortie (3 σ dans les bancs, `fopdt.read_step`). Prévision : 20 points de base par essai (`study.BASELINE_ROWS`), 2 essais, bruit blanc ⇒ P(écart > 3σ après retranchement de la moyenne, variance σ²(1−1/20)) = 0,21 % par point ⇒ **8,0 %** des cas ; observé **7,6 %** (F32a, indépendant du SNR et de L : 6–9 % dans chaque strate) et 8,5 % (F32c). Le refus est donc **le fonctionnement prévu** de la règle de qualification d'essai appliquée à du bruit gaussien, et non un échec d'ajustement. En AR(1) 0,9 (F32b) la ligne de base varie lentement autour de sa moyenne : 3 refus seulement (hypothèse non testée).
- `fit_response` (F32b 120 ; F32c 64 ; F32a 5) : réponse à l'échelon inférieure à 4 × la tolérance (12 σ) : uniquement à **SNR 20** (F32b : 120/122 cas non analysables à SNR 20 ; F32c : 210/336 à SNR 20), décroissant avec l'essai plus long (10 % à L2 → 5–8 % à L5–L8). Essai **insuffisant pour conclure** (absence de preuve), pas incompatibilité.
- Conséquence pour les taux publiés : les bornes de sécurité sont calculées sur les cas analysables ; les cas refusés par l'essai n'aboutissent à aucune recommandation (comportement sûr côté utilisateur : l'essai est refusé, avec actions concrètes dans l'interface). Aucune décision ni seuil n'est modifié. Que 8 % d'essais bruités soient refusés par la règle 3 σ est une conséquence de ce choix de tolérance (non réévalué ici ; l'origine de la tolérance de sortie en exploitation n'a pas été revérifiée dans cette étude).
