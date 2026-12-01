# Résultats — sécurité des réglages issus d'un SOPDT par la chaîne actuelle (F9c, protocole `protocole-securite-SOPDT-F9c.md`) — 2026-12-01

Exécution complète (P2/P3/P6 × SNR 20/50/200 × indices 26000–26199 = 1 800 cas ; 0 plantage, 0 doublon). Données : `donnees-recourse/f9c-securite-SOPDT.jsonl.gz`.

| Critère | Résultat | Seuil | |
|---|---|---|---|
| C1 inaptes parmi les recommandations SOPDT (nouvelles données) | **0/365** = 0 % [0 ; **1,006 %**] | borne sup. ≤ 1 % | **non satisfait de 0,006 point** |
| C2 combiné (F9c + F9b) | 0/553 [0 ; 0,66 %] | borne sup. ≤ 1 % | satisfait |
| C3 information | D0 : 1 082 recommandations (SOPDT 365, FOPDT 717), **0 inapte** ; (F9b : 1/836, FOPDT, P1) | | |

## Lecture et erreur du protocole
1. **Aucun réglage inapte n'a été observé** sur 365 recommandations SOPDT (et 1 082 au total) : le défaut du banc n'a pas masqué un danger de la chaîne par défaut.
2. **Le critère C1 est formellement non satisfait** (borne 1,006 % > 1 %) : **le protocole contenait une erreur de calcul de l'effectif minimal** (299, valeur d'un intervalle unilatéral ; pour l'intervalle bilatéral de Clopper-Pearson à 95 % retenu partout, il faut **367** recommandations sans inapte). Le critère n'est pas modifié : il est déclaré non satisfait ; la clause « rouvrir W9b et F3 » est appliquée sous la forme prévue (nouveau protocole) : F9d, ci-dessous, ajoute des données indépendantes avec l'effectif correct fixé avant exécution.
