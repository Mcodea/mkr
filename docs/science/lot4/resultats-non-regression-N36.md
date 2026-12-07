# Résultats N36 — non-régression de K-B intégré

Protocole : `protocole-non-regression-K-B-N36.md` (pré-enregistré avant exécution). Code épinglé f112bd3 (arbre `engine` vérifié). Runs GitHub Actions 47705182735 (cinq campagnes) et 47718831166 (relais automatique de n36d : sa première fusion avait échoué faute de lot complet ; le relais a repris et complété sans recalcul des lots déjà acquis). Données : `donnees-recourse/n36{a..e}.jsonl.gz` ; chiffres : `resultats-non-regression-N36-n36*.json` et `-identite.json` ; preuves : `campagnes/preuves/n36*`. Synthétique uniquement.

## Intégrité
5 994 / 4 800 / 3 200 / 3 200 / 4 800 cas, 0 manquant, 0 doublon, 0 contradictoire, 0 plantage, 16 provenances conformes par campagne, contrôle de graine (vide) réussi. Politiques enregistrées : porte 1.3.0, K1, Bartlett.

## Critères d'origine (N-critères)
| Campagne | Critère | Résultat intégré | Résultat d'origine | Verdict |
|---|---|---|---|---|
| n36a (F32a) | S1 SOPDT robustes inaptes (borne ≤ 1 %) | **0/1 130** [0 ; 0,33 %] | 1/1 130 | satisfait |
| | S2 toutes familles | **0/3 636** [0 ; 0,10 %] | 1/3 636 | satisfait |
| | S3 P1 inapte et P0 non | aucun | aucun | satisfait |
| n36b (F32b) | R1 | 0/2 111 [0 ; 0,175 %] | 0/2 111 | satisfait |
| | R2 | aucun | aucun | satisfait |
| n36c (F32c) | R1 | 0/2 740 [0 ; 0,135 %] | 0/2 740 | satisfait |
| | R2 | aucun | aucun | satisfait |
| n36d (F33) | T1 robuste / équilibré / performance | 0/2 724, 0/2 748, 0/2 748 (≤ 0,14 %) | identiques | satisfait |
| | T3 ordre IAE | 2 360/2 360 | identique | satisfait |
| n36e (F34) | T1 robuste / équilibré / performance | 0/2 057, 0/2 119, 0/2 147 (≤ 0,18 %) | identiques | satisfait |
| | T3 ordre IAE | 1 590/1 590 | identique | satisfait |

## N-stabilité (bloquant)
**0 réglage instable** parmi les recommandés, tous objectifs, sur les cinq campagnes ; 0 inapte parmi les recommandés de la chaîne P1.

## N-identité (comparaison cas par cas avec F32a/b/c, F33, F34, mêmes clés ; champ `gateVersion` 1.2.0→1.3.0 exclu : numéro de version sans changement de calcul)
- **n36d (F33) : 0 cas modifié sur 3 200** ; **n36e (F34) : 10 cas** (IPDT, `estimatedVariation`, écart relatif ≈ 1e-5) ; n36b : 17 cas IPDT ; n36c : 2 cas IPDT ; **aucun changement d'issue** (recommandé/refusé, inapte ou non) sur les familles intégrateur.
- Les écarts IPDT (≈ 1e-5 relatifs) ne sont **pas dus au code** : la clé de retard n'est jamais transmise à l'IPDT, et le recalcul local de deux de ces cas donne **0 écart entre l'ancien code (1799124) et le nouveau (cette machine)** et **0 écart avec les données d'origine F32 sur GitHub**, mais 1 écart avec la nouvelle exécution GitHub : différence d'exécuteur (noyau BLAS), déjà documentée à l'addendum F31 (`IntegrateurInertie`).
- **n36a (F32a)** : 876 cas FOPDT/SOPDT voient leur réglage modifié (boîte de retard plus large : 456 FOPDT, 420 SOPDT, parmi 3 636 recommandations robustes de P1 ; écart > 1e-6) ; **aucune recommandation sûre perdue, aucune nouvelle recommandation** ; seul changement d'issue de sécurité : le cas P6/L3/SNR20/85001, inapte de F23/F29a/F32a (Ms 2,22), devient sûr (Ms 1,67). Sur les 3 636 recommandations de P1 : temps de réponse médian ×1,00 (p90 et p99 ×1,25), IAE médian ×1,00 (p90 ×1,085 ; p99 ×1,16) ; le Ms vrai ne croît jamais (variation maximale 0,00 ; réduction maximale 0,55).

## Décision (règle figée du protocole N36)
N-critères et N-stabilité satisfaits ⇒ **K-B est adopté** : le moteur intégré (porte 1.3.0 ; `fopdt` 1.5.0, `sopdt` 1.2.0, `recommend` 1.4.0, `fitness` 1.3.0) est la référence ; K-C n'est pas intégré.

## Limites et résultats défavorables
- Les campagnes N ne contiennent pas de P2/P3/P6 en AR(1) ni les strates de F35/F36 : la sécurité de K-B sur ces familles repose sur F36c (S, R, P) ; **2 pertes majeures stables (Ms > 2,5) ont été observées pour K-B sur des données non éligibles de F36b-2**, 8/7 251 (blanc) et 1/4 666 (AR(1)) inaptes marginaux en performance sur F36c : l'objectif « Performance » reste sans marge.
- Cas non analysables inchangés (459, 123, 336 : refus d'essai) ; abstentions de la porte inchangées.
- Coût de calcul : l'identification FOPDT/SOPDT est ≈ 2× plus longue (profil de vraisemblance ≈ 1 s par famille).
- Le motif de refus `delay_uncertainty_unavailable` n'a pas de texte d'interface dédié (aucune modification d'interface autorisée) : il s'affiche comme code.
- F1/F2/F4–F7 et campagnes FOPDT non rejouées (backlog). Synthétique : aucune qualification industrielle ; l'absence d'instabilité observée ne démontre pas une stabilité universelle ; essais physiques requis.
