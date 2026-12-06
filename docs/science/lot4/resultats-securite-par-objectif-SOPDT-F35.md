# Résultats F35 — sécurité par objectif des procédés autorégulants (P2/P3/P6)

Protocole : `protocole-securite-par-objectif-SOPDT-F35.md` (avant code). Run GitHub Actions 47652471376 (code épinglé ff7766a, CI 0a809fc success), indices neufs 94000–94221 (blanc) et 95000–95221 (AR(1) 0,9). Chiffres : `resultats-securite-par-objectif-SOPDT-F35.json` ; données : `donnees-recourse/f35{a,b}.jsonl.gz` ; preuves : `campagnes/preuves/f35*`.

## Intégrité
5 994/5 994 cas par campagne, 0 doublon, 0 plantage, 16 provenances conformes, contrôle de graine (vide) réussi ; 10 cas recalculés par campagne : **0 écart**.

## Critères pré-enregistrés (T1 : borne supérieure 95 % ≤ 1 %, n ≥ 367)
| Campagne | Objectif | Inaptes parmi les recommandations robustes | Verdict T1 |
|---|---|---|---|
| F35a blanc | robuste | 0/3 614 [0 ; 0,10 %] | satisfait |
| | équilibré (T2, F23 reproduit) | 0/3 614 [0 ; 0,10 %] | satisfait |
| | performance | **5/3 614 [0,045 ; 0,32 %]** | satisfait |
| F35b AR(1) | robuste | **2/2 425 [0,010 ; 0,30 %]** | satisfait |
| | équilibré | **6/2 425 [0,091 ; 0,54 %]** | satisfait |
| | performance | **13/2 425 [0,286 ; 0,92 %]** | satisfait, **marge de 0,08 point seulement** |

Au sens du protocole, la sécurité par objectif est démontrée pour les procédés autorégulants P2/P3/P6 dans ces cellules. **Mais les résultats comportent des éléments défavorables qui ne doivent pas être minimisés :**

## Résultats défavorables
1. **Des inaptes existent maintenant** (aucun en F34 pour les intégrateurs). En blanc, performance : 5 cas, tous P6/L8/SNR20, FOPDT retenu, Ms 2,01–2,09 : dépassement marginal de la limite (2,0) de l'objectif, P0 non inapte (Ms 1,74–1,85) : conséquence prévue de l'absence de marge de l'objectif « performance ». En AR(1) : 21 couples (cas × objectif) inaptes, tous sur SOPDT/FOPDT à SNR 20–50, L 3–5.
2. **Des boucles instables ou à Ms très élevé sont recommandées en AR(1)** : P3/L3/SNR20/95136 (équilibré Ms 7,9 ; performance Ms 39,7 et boucle instable ; robuste Ms 2,54), P2/L5/SNR20/95069 (robuste Ms 6,5 ; équilibré instable), P2/L5/SNR50/95083 (performance Ms 5,0), P6/L3/SNR50/95046 (performance Ms 3,4). Ces cas sont déclarés « robustes » (variation estimée disponible, 0,05–0,43) : l'incertitude estimée n'a pas couvert l'erreur réelle. Dans 19/21 cas (robuste 2/2, équilibré 6/6, performance 11/13) la référence P0 (sans la chaîne P1) est aussi inapte : la chaîne de recours ne les corrige pas.
3. **Couverture** (équilibré) : blanc 3 614/5 994 (60 %), AR(1) 2 425/5 994 (40 %) ; abstentions 1 880 (31 %) et 3 460 (58 %) ; par SNR en AR(1) : 980/1 998 (20), 860 (50), 585 (200). Cas non analysables : 498 (blanc, refus d'essai `fit_baseline`, ≈ 8 %) et 56.
4. **Compromis** : en blanc l'ordre IAE(performance) ≤ (équilibré) ≤ (robuste) est respecté dans 95,6 % des cas (3 456/3 614), contre 100 % pour les intégrateurs (F33) ; en AR(1) 97,7 % ; performance/équilibré ×0,96 en médiane (blanc) : le gain de l'objectif performance est faible (×0,96) sur ces procédés alors que son risque est le plus élevé.
5. Sélection parmi les recommandations : FOPDT 2 432 / SOPDT 1 182 (blanc) ; 1 724 / 701 (AR(1)).

## Décision (règle figée avant résultats)
T1 satisfait pour les six couples ⇒ **aucune mention « sécurité non démontrée » n'est imposée par le protocole** ; aucun seuil ni limite d'objectif n'est modifié. Au vu des éléments 1–2, **il est recommandé (non décidé) de présenter l'objectif « performance » avec une mise en garde pour les procédés autorégulants en présence de bruit coloré** : la borne ≤ 1 % n'est tenue que de justesse (0,92 %), et les violations incluent des boucles instables. Toute modification de l'écran ou des textes exige l'autorisation de l'utilisateur et un protocole distinct (l'analyse des mécanismes des cas instables n'est pas faite ici).

## Limites
Synthétique ; P2/P3/P6 seulement ; un seul coefficient AR(1) ; pas de perturbation de charge ; rejeu sans données physiques ; non qualifié industriellement. Les cas inaptes de F35b n'ont pas été instruits (cause : sous-estimation de l'incertitude du second pôle ? ajustement SOPDT à SNR 20 ? non testé).
