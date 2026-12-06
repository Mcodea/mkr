# Résultats F34 — sécurité par objectif en bruit coloré AR(1) 0,9

Protocole : `protocole-securite-par-objectif-bruit-colore-F34.md` (avant code). Run GitHub Actions 47645286781 (code épinglé 93e2bd3, CI 40d3ecb success), indices neufs 93000–93199. Chiffres : `resultats-securite-par-objectif-bruit-colore-F34.json` ; données : `donnees-recourse/f34.jsonl.gz` ; preuves : `campagnes/preuves/f34-*`.

## Intégrité
4 800/4 800 cas, 0 doublon, 0 plantage, 16 provenances conformes, contrôle de graine (vide) réussi ; 10 cas recalculés localement : **0 écart** (discret exact, flottants 1e-6). Politiques enregistrées : Bartlett + K1, porte 1.3.0.

## Critères pré-enregistrés
| Objectif | T1 inaptes parmi les recommandations robustes | Verdict |
|---|---|---|
| robuste | 0/2 057 [0 ; 0,179 %] | satisfait |
| équilibré (T2) | 0/2 119 [0 ; 0,174 %] | satisfait |
| performance | 0/2 147 [0 ; 0,172 %] | satisfait |

**La sécurité par objectif est démontrée en bruit AR(1) 0,9 (synthétique, I1/I2, SNR 20/50/200, L 2–8)** : effectifs ≫ 367, aucun inapte.

## Informations (T3) et résultats défavorables
- **Couverture réduite** (déjà connue) : abstentions de la porte 2 198/4 800 (45,8 %) ; recommandations (objectif équilibré) 2 136/4 800 (44,5 %) — par SNR : 20 → 581/1 600, 50 → 758/1 600, 200 → 797/1 600. En bruit blanc (F33) : 2 748/3 200 (≈ 86 %). La sécurité est donc obtenue **au prix de l'abstention** ; ce n'est pas une amélioration de la couverture.
- Cas non analysables : 142 (refus d'essai du moteur, voir l'instruction dans `resultats-non-regression-profil-bruit-F32.md`).
- Refus après porte : robuste 386, équilibré 324, performance 295.
- Compromis IAE comme en bruit blanc : performance/équilibré ×0,833 (P10–P90 0,738–0,874) ; équilibré/robuste ×0,687 ; performance/robuste ×0,561 ; ordre attendu respecté dans 1 590/1 590 cas.

## Limites
Synthétique ; un seul coefficient AR(1) (0,9) ; I1/I2 seulement ; recommandations en nombre réduit pour SNR 20 (581) ; aucune donnée physique ; non qualifié industriellement. Les familles FOPDT/SOPDT par objectif en bruit coloré ne sont pas couvertes.
