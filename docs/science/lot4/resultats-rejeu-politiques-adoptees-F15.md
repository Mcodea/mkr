# Résultats — réexamen des campagnes affectées par l'erratum des politiques (F15) — 2026-12-03

Protocole : `protocole-rejeu-politiques-adoptees-F15.md` (+ addendum 1, avant le bras témoin). Banc d'origine **inchangé** exécuté par `run_replay.py` sous les politiques **adoptées** (inscrites dans 100 % des lignes), indices d'origine + 40 000, analyseurs et critères d'origine (`finalize_replay.py`). Données : `donnees-recourse/f15_*.jsonl.gz` ; chiffres : `resultats-rejeu-F15-*.json`. Intégrité : tous les rejeux sont complets, 0 doublon, 0 plantage final.

## Verdicts (critères d'origine, inchangés)
| Campagne | Cas | Verdict d'origine → rejeu adopté | Conclusion |
|---|---|---|---|
| W8-IPDT2 (région de profil) | 900 | R1 ✓ R2 ✓ R3 ✗ → identique ; P2 : 0/399 inaptes | décision confirmée (non adoptée) |
| F4 (non-linéarité) | 900 | N1 ✗ → identique (la chaîne s'abstient partout) | confirmée |
| F5 (tolérance déclarée) | 1 800 | D10/D20/D30 identiques ; D30 : 0/816 inaptes (1/796 à l'origine) | confirmée |
| F6 (boucle fermée) | 720 | C1 ✗ C2 ✗ → identique | confirmée |
| F7 (boucle fermée v2) | 1 800 | G1 ✗ G2 ✗ **G3 ✗→✓** (acceptation 10,2 % contre 9,4 %, seuil 10 %), adoption ✗ → ✗ | écart **favorable** seul ; décision inchangée (G1/G2 non satisfaits : 5/184 inaptes) |
| W8-v2 (incertitude intégrateur) | 1 800 | U2b : V1_99 ✓ V2 ✓ (5/1312, borne 0,89 %) V3 ✓ → identique ; V1 (95 %) ✗→✓ | décision U2b confirmée |
| W8-IPDT | 900 | I1 ✓ I2 ✓ → identique | confirmée |
| F3 (orientation aide) | 4 320 | H1–H4 identiques | confirmée |
| **F2** (factorielle) | 3 240 | aucune configuration adoptable, à l'origine comme au rejeu ; **G4 ✓→✗ pour O0E0C0 et O0E1C0** (couverture autorégulants −11,5 pts contre A0, borne ≥ −5 requise) | **écart défavorable imputé aux politiques** (témoin historique : G4 ✓, diff 0,0) ; configurations **avec comparaison automatique (C1) non affectées** ; aucune adoption en jeu, donc décision inchangée |
| **F1** (comparaison de familles) | 4 800 | **G1 ✓→✗, G5 ✓→✗**, G3 ✗ → ✗ ; inaptes B1 sur intégrateurs 12/551 (0/559 à l'origine) | **écart défavorable NON imputable aux politiques** : le témoin historique donne exactement le même résultat (G1 ✗, G5 ✗, 12/551) ; il vient de l'**évolution du moteur** depuis F1 |

## Écarts défavorables publiés
1. **F1 / moteur actuel** : sur le banc F1, la chaîne B1 (orientation → comparaison de familles → réglage) recommande des réglages inaptes sur des intégrateurs (12/551 = 2,2 %, [1,1 ; 3,8] %) — critère « 0 inapte » de l'origine non reproduit. Indépendant des politiques. **Instruction préliminaire (non concluante, lecture des lignes)** : sur l'ensemble des intégrateurs réglés par B1, 54/1 099 réglages dépassent Ms 2,0 (I1 : 42, I2 : 12), tous à SNR 20 ou 50, tous avec la famille `Integrateur` ; le banc F1 règle l'intégrateur avec les seules erreurs-types locales (politique U0 de W8, 8,1 % d'inaptes dans W8-v2), que la production a remplacée par la région de profil à 99 % (U2b, 5/1 312). Hypothèse : le banc F1 n'est pas représentatif du chemin de production pour les intégrateurs. **Non démontré** : à vérifier par un protocole pré-enregistré rejouant B1 avec la politique U2b. Rappel : cette chaîne B1 de F1 n'est pas le chemin de production (F3/W8/W8-IPDT s'y sont substitués et sont confirmés ci-dessus), mais le défaut n'est pas écarté tant que non instruit.
2. **F2, configurations sans comparaison automatique** : sous politiques adoptées, la couverture des autorégulants baisse de 11,5 pts par rapport au chemin A0 ; mécanisme non élucidé ; configurations non branchées par défaut.
3. **Défaut du banc découvert en route** : `erratum-harnais-integrateur.md` (358 plantages W8-v2 corrigés, cas recalculés, lignes de plantage archivées).

## Limites
Rejeux sur indices neufs mais mêmes plantes synthétiques, bruit blanc/AR(1) des originaux ; le moteur actuel (et non celui de l'époque) est exécuté ; « confirmé » signifie « critères d'origine inchangés sur données neuves », pas qualification. W9/W9b (comparent les politiques), règle de la moitié IPDT (indépendante, test), W1–W7 (politiques par défaut) non rejoués.

**Suivi (F16, `resultats-F1-integrateurs-profil-F16.md`)** : avec l'incertitude de profil de la production, les inaptes d'intégrateurs passent de 54/1 099 à 5/1 100 (borne 1,06 %) : l'écart F1 est en grande partie un artefact de banc ; résidu non démontré ≤ 1 %.
