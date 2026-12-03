# Protocole pré-enregistré — réexamen des campagnes affectées par l'erratum des politiques (F15) — v1.0, 2026-12-02, AVANT le code et l'exécution

## Motif
`erratum-politiques-banc.md` : les bancs qui importent `run_factorial` & co. s'exécutaient sous les politiques **historiques** (porte à résidus blancs, `COLORED_NOISE_POLICY="white"`). F9–F10b ont été rejoués (F11/F11c) ; **les campagnes suivantes n'ont pas été rejouées** et les décisions qu'elles fondent restent mesurées sur la chaîne historique, pas sur la chaîne adoptée.

## Inventaire (lu dans le code des bancs, `legacy_policies.use_historical()` à l'import)
| Campagne | Banc | Protocole | Décision qu'elle fonde | Affectée ? |
|---|---|---|---|---|
| F2 | run_factorial | protocole-etude-factorielle-F2 | orientation × extension × comparaison | oui |
| F3 | run_factorial3 | protocole-orientation-aide-F3 | orientation = aide | oui |
| F4 | run_nonlinear | protocole-non-linearite-F4 | sécurité de la chaîne sur procédé non linéaire | oui |
| F5 | run_declared | protocole-tolerance-declaree-F5 | suppression de la saisie de variation | oui |
| F6/F7 | run_closedloop | protocole-boucle-fermee-F6/F7 | identification en boucle fermée | oui |
| W8 / W8-v2 | run_incertitude | protocole-incertitude-integrateur(-v2) | incertitude du chemin intégrateur | oui |
| W8-IPDT | run_incertitude_ipdt | protocole-incertitude-ipdt | idem IPDT | oui |
| W8-IPDT2 | run_profile_ipdt | protocole-profil-IPDT | région de profil IPDT (documentée « adoptées » à tort) | oui |
| F1 | run_families | protocole-comparaison-familles | comparaison de familles | oui |
| W9/W9b | run_noise(2) | protocole-bruit-colore-W9(b) | **compare explicitement** les politiques (G0/G1/G1E) | non : l'objet de l'étude |
| règle de la moitié IPDT | run_half_rule | protocole-regle-de-la-moitie-IPDT | structure PI/PID sur intégrateur, déterministe, sans identification ni porte | non (argument : aucun ajustement ni porte n'intervient ; vérifié par un test) |
| W1–W7, tolérance, classification, orientation, tests appariés, queue | run_tailrule, run_tolerance, run_classification, run_orientation, run_pairedtests | — | n'importent pas `run_factorial` : politiques par défaut du moteur (adoptées) | non |

## Plan : rejeu à l'identique avec les politiques ADOPTÉES
Pour chaque campagne **affectée**, les cas sont régénérés par le **même banc, le même protocole, les mêmes critères figés** (ceux du protocole d'origine, évalués par l'analyseur d'origine, sans modification), avec pour seul changement les politiques adoptées (`COLORED_NOISE_POLICY="effective_dof"`, `NOISE_AWARE_RESIDUALS=True`), fixées après les imports, vérifiées par assertion et inscrites dans chaque ligne (`policies`). Les indices sont **disjoints** de l'original et de tous les autres jeux : indice d'origine + 40 000. Même effectif que l'original.
Ordre (criticité décisionnelle) : (1) W8-IPDT2, (2) F4, (3) F5, (4) F6 puis F7, (5) W8-v2, (6) W8-IPDT, (7) F3, (8) F2, (9) F1.

## Critères (figés, par campagne)
- **R-a** : chaque critère du protocole d'origine, évalué sur les données rejouées, est comparé au verdict **publié** de l'original ; un critère **satisfait à l'origine et non satisfait au rejeu** (ou devenu « non évaluable ») est un **écart de verdict**.
- **R-b** : les nombres d'inaptes (vérité `inept`) par bras sont publiés avec bornes de Clopper-Pearson, original et rejeu côte à côte.
- **R-c** : intégrité (cas attendus = cas lus, 0 plantage, 0 doublon, `policies` adoptées dans 100 % des lignes) ; sinon le rejeu n'est pas déclaré terminé.
**Décision** : aucun écart de verdict → la décision d'origine est **confirmée sous la chaîne adoptée** (sur données synthétiques, bruit et plantes de l'original). Écart de verdict → la décision correspondante est **rouverte** (nouveau protocole, aucun seuil modifié, la chaîne adoptée n'est pas assouplie) et la limite est publiée dans le registre. Les campagnes non rejouées restent déclarées **non réexaminées**.

## Limites
Même synthétique et mêmes plantes que l'original ; seuls les politiques changent ; ≠ qualification industrielle. Une campagne non terminée n'est pas présentée comme réexaminée.

## Addendum 1 (2026-12-03, AVANT l'exécution du bras témoin) — le rejeu mélange politiques ET évolution du moteur
Le rejeu F15 exécute le **moteur actuel** ; les campagnes anciennes (F1, F2…) ont été mesurées sur le moteur de leur époque (avant IPDT, orientation v3, W8…). Un écart de verdict au rejeu peut donc venir de l'évolution du moteur et non des politiques : l'affirmation « seules les politiques changent » du protocole est **inexacte** pour ces campagnes. Correctif : **bras témoin** = même banc, mêmes indices décalés, moteur actuel, politiques **historiques** (`run_replay.py --policies historical`) pour toute campagne présentant un écart de verdict défavorable (F1, F2). Critère : l'effet des politiques est le contraste rejeu adopté − témoin historique, évalué par les **mêmes critères figés** ; un écart de verdict est imputé aux politiques seulement s'il apparaît entre ces deux bras ; sinon il est imputé à l'évolution du moteur et publié comme tel. Aucun seuil modifié.
