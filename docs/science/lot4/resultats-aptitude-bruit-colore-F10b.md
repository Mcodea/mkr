# Résultats — aptitude estimée sous bruit coloré, ligne de base de 100 points (F10b, protocole `protocole-aptitude-bruit-colore-F10b.md`) — 2026-12-02

Exécution complète (1 000 cas, indices 29000–29049 ; 0 plantage, 0 doublon, 235 sans critères calculables, 765 analysables). Données : `donnees-recourse/f10b-aptitude-bruit-colore-base100.jsonl.gz`.

## Verdict (critères figés) : E2 CONFIRMÉ sous bruit AR(1) — marge de sécurité mince
| Critère | Résultat | Seuil | |
|---|---|---|---|
| S1 inaptes de E2, tous cas / voie « apte » | **1/677** = 0,15 % [0,004 ; **0,82 %**] | borne sup. ≤ 1 % | satisfait (marge mince) |
| S2 couverture E2 − D0 | +88,4 pt [+85,9 ; +90,6] | borne inf. ≥ −1 pt | satisfait |
| S2 inaptes E2 − D0 | +0,13 pt [0 ; **0,39**] | borne sup. ≤ +0,5 pt | satisfait |
Le seul réglage inapte : P2, φ = 0,9, SNR 50, indice 29002, SOPDT, variation estimée 19 %, stable mais Ms vrai = 2,22 > 2,0. Familles retenues : FOPDT 470, SOPDT 207. P5 (non-linéarité) : 37 % de couverture (23/63, 44/91), les autres plantes ≈ 100 %.
## Anomalie à instruire (non résolue, publiée)
**D0 s'abstient dans les 765 cas**, y compris avec 100 points de ligne de base où la porte sensible au bruit (W9b) devrait être active, alors que W9b mesurait une couverture élevée. Différences possibles du banc avec W9b (non vérifiées) : tolérance de mesure 3 σ au lieu de 5 σ, critères suggérés, bruit de palier. Tant que ce n'est pas élucidé, la comparaison E2 − D0 sous bruit coloré n'est pas un jugement de la porte de W9b : **seule la sécurité de la voie estimée (S1) est interprétable**. Tâche inscrite au registre (reproduire un cas de W9b avec le banc F10b et isoler la cause).
## Limites
Synthétique ; AR(1) ; ≠ qualification industrielle ; marge de sécurité mince (borne 0,82 %).
