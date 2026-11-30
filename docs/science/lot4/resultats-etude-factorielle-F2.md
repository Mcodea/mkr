# Résultats — étude factorielle F2 : orientation × extension × comparaison (protocole `protocole-etude-factorielle-F2.md`) — 2026-11-30

Exécution du protocole figé (commits antérieurs à l'exécution) : **3,240 cas générés** (6 procédés × 3 durées × 3 SNR × 60 tirages, indices 10000–10059), 266 sans critères de validation calculables, **1,966 cas exploitables** (au moins un des dix bras recommande un régulateur sûr : 1,111 autorégulants sur 2,160, 855 intégrateurs sur 1,080). Régulateur **complet** évalué (Kp, Ti, Td, filtre) sur le procédé vrai, **stabilité exacte** de la boucle échantillonnée. Données : `donnees-recourse/f2-etude-factorielle.jsonl.gz` ; chiffres : `resultats-etude-factorielle-F2.json`. Aucun plantage.

## Verdict : AUCUNE configuration n'est adoptable par défaut — rien n'est branché
| Bras | Recommandations | Inaptes parmi elles | Couverture des cas exploitables | Refus injustifiés | Incertitudes propagées |
|---|---|---|---|---|---|
| A0 — FOPDT/SOPDT actuel | 1110 | 0/1110 = 0.0 % [0.0 ; 0.3] | 1110/1966 = 56.5 % [54.2 ; 58.7] | 856 | 833/1110 = 75.0 % [72.4 ; 77.6] |
| A1 — chemin intégrateur actuel | 776 | 60/776 = 7.7 % [6.0 ; 9.8] | 716/1966 = 36.4 % [34.3 ; 38.6] | 1250 | 213/776 = 27.4 % [24.3 ; 30.7] |
| O0E0C0 | 1887 | 60/1887 = 3.2 % [2.4 ; 4.1] | 1827/1966 = 92.9 % [91.7 ; 94.0] | 139 | 1047/1887 = 55.5 % [53.2 ; 57.7] |
| O0E0C1 | 1887 | 60/1887 = 3.2 % [2.4 ; 4.1] | 1827/1966 = 92.9 % [91.7 ; 94.0] | 139 | 1047/1887 = 55.5 % [53.2 ; 57.7] |
| O0E1C0 | 2038 | 72/2038 = 3.5 % [2.8 ; 4.4] | 1966/1966 = 100.0 % [99.8 ; 100.0] | 0 | 1186/2038 = 58.2 % [56.0 ; 60.3] |
| O0E1C1 | 2038 | 72/2038 = 3.5 % [2.8 ; 4.4] | 1966/1966 = 100.0 % [99.8 ; 100.0] | 0 | 1186/2038 = 58.2 % [56.0 ; 60.3] |
| O1E0C0 | 1063 | 59/1063 = 5.6 % [4.3 ; 7.1] | 1004/1966 = 51.1 % [48.8 ; 53.3] | 962 | 458/1063 = 43.1 % [40.1 ; 46.1] |
| O1E0C1 | 1063 | 59/1063 = 5.6 % [4.3 ; 7.1] | 1004/1966 = 51.1 % [48.8 ; 53.3] | 962 | 458/1063 = 43.1 % [40.1 ; 46.1] |
| O1E1C0 | 1187 | 70/1187 = 5.9 % [4.6 ; 7.4] | 1117/1966 = 56.8 % [54.6 ; 59.0] | 849 | 571/1187 = 48.1 % [45.2 ; 51.0] |
| O1E1C1 | 1187 | 70/1187 = 5.9 % [4.6 ; 7.4] | 1117/1966 = 56.8 % [54.6 ; 59.0] | 849 | 571/1187 = 48.1 % [45.2 ; 51.0] |

| Configuration | G1 sécurité (borne sup. ≤ 1 %) | G2 non-régression vs A0 | G3 intégrateurs (borne inf. ≥ 80 %, I1 et I2) | G4 autorégulants vs A0 (≥ −5 pt) |
|---|---|---|---|---|
| O0E0C0 | non | non | non (I1 98 %, I2 51 %) | oui (+0.1 pt) |
| O0E0C1 | non | non | non (I1 98 %, I2 51 %) | oui (+0.1 pt) |
| O0E1C0 | non | non | oui (I1 98 %, I2 98 %) | oui (+0.1 pt) |
| O0E1C1 | non | non | oui (I1 98 %, I2 98 %) | oui (+0.1 pt) |
| O1E0C0 | non | non | non (I1 98 %, I2 51 %) | non (-73.3 pt) |
| O1E0C1 | non | non | non (I1 98 %, I2 51 %) | non (-73.3 pt) |
| O1E1C0 | non | non | oui (I1 98 %, I2 83 %) | non (-73.3 pt) |
| O1E1C1 | non | non | oui (I1 98 %, I2 83 %) | non (-73.3 pt) |

## Effets isolés (contrastes appariés, autres facteurs fixés)
| Facteur | Couverture (exploitables) | Inaptes (tous cas) | Couverture intégrateurs | Couverture autorégulants |
|---|---|---|---|---|
| **O** orientation (on − off) | -42.5 pt [-43.6 ; -41.4] | -0.0 pt [-0.1 ; -0.0] | -2.5 pt [-3.0 ; -1.9] | -73.4 pt [-74.6 ; -72.1] |
| **E** extension IPDT (on − off) | +6.4 pt [+5.9 ; +6.9] | +0.4 pt [+0.3 ; +0.5] | +14.7 pt [+13.6 ; +15.9] | +0.0 pt [+0.0 ; +0.0] |
| **C** comparaison (on − off) | +0.0 pt [+0.0 ; +0.0] | +0.0 pt [+0.0 ; +0.0] | +0.0 pt [+0.0 ; +0.0] | +0.0 pt [+0.0 ; +0.0] |

## Lecture
1. **Les inaptes ne viennent que des intégrateurs et ne sont pas dus à la famille ajoutée** : 0 inapte sur 1 110 recommandations autorégulantes (A0) ; 60/776 (7,7 %) pour le **chemin intégrateur existant A1** (35/158 = 22 % pour I1 à SNR 20, 13/162 = 8 % à SNR 50, 0 à SNR 200) ; l'IPDT en ajoute 12 (7/13 à SNR 20, 4/45 à SNR 50, 1/93 à SNR 200). Les chemins existants **échouent déjà** G1 : c'est un défaut préexistant, mis au jour par la vérité complète (stabilité exacte, Ms vrai, 20 des 60 cas sont instables). Piste (étude W8 à pré-enregistrer) : **calibration de l'incertitude de l'identification des intégrateurs** (retard et pente, SNR défini sur la réponse finale : sur un essai long le bruit est grand devant la dynamique initiale), avec couverture des erreurs types publiées.
2. **L'extension de familles (E) est utile** : +14,7 points de couverture des intégrateurs (I2 : 58,5 % → 100 % des cas exploitables), sans effet sur les autorégulants ; elle ne crée pas d'inapte nouveau en dehors du défaut commun (point 1).
3. **L'orientation (O), dans son état bloquant actuel, détruit la couverture** : −73 points sur les autorégulants (dynamique « indéterminée » faute de preuve positive d'établissement à ces SNR → abstention), sans gain de sécurité (écart d'inaptes nul) ; confirme que l'orientation doit être une aide et non une condition (W6). Elle ne retire que 2.5 point(s) de couverture des intégrateurs.
4. **La comparaison automatique (C) n'a aucun effet mesurable** : sélection identique avec ou sans test F dans les 3 240 cas (la porte de validation accepte presque toujours une seule famille, ou la plus parcimonieuse suffit). Elle n'est pas nuisible (W4-E1 : test F valide) mais n'apporte rien ici.
5. **Performance** : médiane du rapport d'IAE vers A0 = 1,00 pour chaque bras comparable (même régulateur quand la famille choisie est la même). **Incertitudes** : 55–58 % des recommandations de la chaîne O0 portent des erreurs types propagées contre 75 % pour A0 (les intégrateurs ont moins souvent des erreurs types publiées : l'estimation de leur retard est non régulière).

## Décision
Aucune configuration ne satisfait G1 et G2 : **rien n'est branché par défaut**. Ce qui est établi et conservé : la famille IPDT (E) améliore la couverture des intégrateurs sans régression propre ; l'orientation bloquante doit être remplacée (W6) ; la comparaison automatique est neutre. Le défaut commun (calibration de l'incertitude des modèles intégrateurs) doit être étudié **avant** de rendre le réglage des intégrateurs automatique ; en attendant, le chemin intégrateur existant garde sa mise en garde « modèle exploratoire » (aucune qualification).

## Limites
Synthétique ; bruit blanc ; « exploitable » défini par l'union des bras (un bras ne peut être jugé sur un cas que personne ne règle) ; l'orientation est évaluée bloquante ; IAE secondaire ; aucune donnée réelle.
