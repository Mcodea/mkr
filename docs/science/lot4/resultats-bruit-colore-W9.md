# Résultats — critère de résidus sensible au bruit de palier (W9, protocole `protocole-bruit-colore-W9.md` + addendum 1) — 2026-11-30

Exécution du protocole figé : **4,320 cas** (6 procédés × 2 durées × 2 SNR × 3 bruits × 2 paliers × 30 tirages, indices 17000–17029 ; aucun doublon, aucun plantage), 2,483 exploitables. Données : `donnees-recourse/w9-bruit-colore.jsonl.gz`.

## Verdict : G1 NON adopté (K1 et K4 non satisfaits) ; résultat publié
| Critère | Résultat | Seuil | |
|---|---|---|---|
| **K1** inaptes parmi les recommandations de G1 | 19/2502 = 0.8 % [0.5 ; 1.2] (G0 : 0/981 = 0.0 % [0.0 ; 0.4]) | borne sup. ≤ 1 % | **non satisfait** (1,2 %) |
| K2 bruit blanc, palier 100 : inaptes G1 − G0 ; couverture G1 − G0 | +0.0 pt [+0.0 ; +0.0] ; +4.0 pt [+2.5 ; +6.0] | ≤ +0,5 pt ; ≥ −1 pt | satisfait |
| K3 bénéfice sous AR(1), palier 100 : couverture G1 − G0 | +100 pt [+100 ; +100] | borne inf. ≥ +10 pt | satisfait |
| **K4** palier court : décisions G1 = G0 | **733 décisions différentes** | identiques | **non satisfait** |

Couverture des cas exploitables :
| Bruit | Palier (points/essai) | G0 (actuel) | G1 (candidat) |
|---|---|---|---|
| white | 20 | 483/551 = 87.7 % [84.6 ; 90.3] | 551/551 = 100.0 % [99.3 ; 100.0] |
| white | 100 | 498/519 = 96.0 % [93.9 ; 97.5] | 519/519 = 100.0 % [99.3 ; 100.0] |
| ar05 | 20 | 0/510 = 0.0 % [0.0 ; 0.7] | 510/510 = 100.0 % [99.3 ; 100.0] |
| ar05 | 100 | 0/522 = 0.0 % [0.0 ; 0.7] | 522/522 = 100.0 % [99.3 ; 100.0] |
| ar09 | 20 | 0/85 = 0.0 % [0.0 ; 4.2] | 85/85 = 100.0 % [95.8 ; 100.0] |
| ar09 | 100 | 0/296 = 0.0 % [0.0 ; 1.2] | 296/296 = 100.0 % [98.8 ; 100.0] |

## Lecture
1. **Le défaut est confirmé et le candidat le corrige** : sous bruit AR(1) (φ = 0,5 ; 0,9) la porte actuelle ne laisse passer **aucun** cas (0/1 400 environ), G1 en couvre 100 % ; sous bruit blanc G1 améliore même la couverture (+4 pt) sans inapte supplémentaire.
2. **K1 manque de peu et révèle la vraie cause de risque** : les 19 inaptes de G1 viennent presque tous de l'**intégrateur pur à SNR 50 sous bruit corrélé** (I1 : 10 cas à φ = 0,9 ; 4 à φ = 0,5) et, pour 5 cas, de modèles FOPDT/SOPDT réglés **sans incertitude quantifiée** (les erreurs-types sont retenues quand les résidus sont corrélés). Ce n'est pas l'acceptation du modèle qui est en cause mais l'**incertitude** : l'intervalle de profil de l'intégrateur (W8) et les erreurs-types locales supposent des résidus blancs ; sous bruit coloré elles sont trop étroites.
3. **K4 : erreur du protocole** — le palier minimum de 20 points par essai fait n_b = 40, égal au seuil d'activation (≥ 40) : G1 agit donc aussi à 20 points, contrairement à ce que le protocole affirmait (« identique par construction »). Le critère est publié tel quel, sans réinterprétation.
## Décision
Rien n'est modifié par défaut. Suite (nouveau protocole, données neuves) : **G1 + incertitude corrigée de l'autocorrélation** — degrés de liberté effectifs de l'intervalle de profil et inflation des erreurs-types locales par n/n_eff avec n_eff = n(1 − ρ̂)/(1 + ρ̂) (Bretherton et al. 1999 ; Zięba 2010), publiées même quand les résidus sont corrélés — `protocole-bruit-colore-W9b.md`.
## Limites
Synthétique ; bruit gaussien AR(1) ; Fisher-z approximatif pour séries autocorrélées ; aucune donnée réelle.
