# Résultats F33 — rejeu de F24 (sécurité par objectif) sous `validation_gate` 1.3.0

Protocole : `protocole-rejeu-compromis-par-objectif-sous-1.3.0-F33.md` (avant code). Run GitHub Actions 47639677010 (code épinglé fdc7458, CI 9256333 success). Chiffres : `resultats-rejeu-compromis-par-objectif-F33.json` ; données : `donnees-recourse/f33.jsonl.gz` ; preuves : `campagnes/preuves/f33-*`.

## Intégrité
3 200/3 200 cas, 0 doublon, 0 plantage, 16 provenances conformes, contrôle de graine (vide) réussi ; 10 cas recalculés localement : **0 écart** (discret exact, flottants 1e-6). Politiques enregistrées : Bartlett + K1 `marriott_pope`, porte 1.3.0.

## Critères (ceux de F24, inchangés)
| Objectif | T1 inaptes parmi les recommandations robustes | F24 (porte d'alors) | Verdict |
|---|---|---|---|
| robuste | 0/2 724 [0 ; 0,135 %] | 0/2 709 | satisfait |
| équilibré (T2) | 0/2 748 [0 ; 0,134 %] | 0/2 733 | satisfait |
| performance | 0/2 748 [0 ; 0,134 %] | 0/2 733 | satisfait |

La sécurité par objectif de F24 est **confirmée sous l'état de production 1.3.0** (synthétique, bruit blanc, mêmes indices 86000–86199).

## Informations (T3 et comparaison à F24)
- Compromis IAE : performance/équilibré médiane ×0,837 (P10–P90 0,733–0,873, max 0,904) ; équilibré/robuste ×0,686 (0,639–0,760) ; performance/robuste ×0,566 ; ordre attendu IAE(performance) ≤ IAE(équilibré) ≤ IAE(robuste) respecté dans 2 360/2 360 cas (F24 : ×0,84 et ×0,69, ordre 100 %).
- Refus : robuste 40, équilibré 16, performance 16 (parmi les cas analysés).
- Issues différentes de F24 (mêmes clés) : **16/3 200** — surtout des abstentions de F24 devenues des recommandations (12), des refus ou refus de réglage devenus recommandations (4) ; aucun inapte parmi elles (0 inapte dans chaque objectif).

## Limites
- Cas non analysables : 328 (identique à F24) : refus d'essai du moteur, voir l'instruction dans `resultats-non-regression-profil-bruit-F32.md`.
- Rejeu sur les mêmes indices que F24 (pas de données neuves) ; bruit blanc uniquement : la sécurité par objectif en bruit coloré n'est pas couverte ; 0 inapte avec n ≈ 2 700 donne une borne ≈ 0,13 % mais ne vaut que pour ces cellules (I1/I2, SNR 20/50, L 2–8).
- Synthétique ; non qualifié industriellement.
