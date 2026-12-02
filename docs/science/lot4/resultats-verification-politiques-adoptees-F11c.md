# Résultats — F11c : effectif complémentaire de la partie A sous politiques adoptées (protocole `protocole-verification-politiques-adoptees-F11c.md`) — 2026-12-02

Exécution complète (1 500 cas, indices 32000–32099 ; 0 plantage, 0 doublon). Jeu cumulé indépendant F11a + F11c : 3 000 cas. Données : `donnees-recourse/f11c-politiques-adoptees-blanc-complement.jsonl.gz` ; chiffres du cumul : `resultats-verification-politiques-adoptees-F11c.json`.

## Verdict : E2 CONFIRMÉ sous politiques adoptées (bruit blanc) ; **V0 SOPDT de la chaîne par défaut NON satisfait (1/374)**
| Critère (cumul F11a + F11c) | Résultat | Seuil | |
|---|---|---|---|
| (i) S1 inaptes de E2, voie « apte » | **0/628** [0 ; 0,59 %] | borne sup. ≤ 1 % | **satisfait** |
| S1 inaptes de E2, tous cas | 1/2 407 [0,001 ; 0,23 %] | ≤ 1 % | satisfait |
| V0 inaptes de D0, tous cas | 1/1 809 [0,001 ; 0,31 %] | ≤ 1 % | satisfait |
| **V0 inaptes de D0, SOPDT** | **1/374 = 0,27 % [0,007 ; 1,48 %]** | ≤ 1 % (374 ≥ 367 évaluable) | **NON satisfait** |
| S2a couverture E2 − D0 (P2/P3/P6, SNR 200) | +51,2 pt [+46,9 ; +55,3] | ≥ +20 | satisfait |
| S2b (P5 faible) | +89,8 pt [+84,9 ; +94,1] | ≥ +20 | satisfait |
| S3 P1 : couverture ; inaptes | +0,7 pt [+0,2 ; +1,4] ; ±0 | ≥ −1 ; ≤ +0,5 | satisfait |
## Le cas inapte (le même pour D0 et E2)
P2, SNR 20, indice 32072 : famille SOPDT « compatible » (erreur relative 5 %), réglage recommandé **sans incertitude quantifiée** (`uncertaintyQuantified = false` : erreurs-types SOPDT non publiées), stable mais Ms vrai = 2,156 > 2,0. C'est la signature déjà connue (leçon de W8 pour l'intégrateur) : **un réglage sur le seul modèle nominal est moins sûr**. E2 ne l'évite pas, car la variation estimée n'est appliquée qu'aux familles « apte » (non « compatibles »).
## Conséquences
1. **E2 reste en service** (voie « apte » : 0/628) ; l'estimation automatique de la variation est confirmée sous les politiques adoptées.
2. **La chaîne par défaut n'est pas démontrée sûre à 1 % pour les recommandations SOPDT** sous les politiques adoptées (1/374, borne 1,48 %) : la décision de confiance pour le SOPDT (W9b/F3, F9d) est **rouverte** pour les cas sans incertitude quantifiée.
3. **Piste pré-enregistrée (F12)** : appliquer aussi la variation estimée (erreur de validation, écart entre essais) aux familles « compatibles » dont l'incertitude n'est pas quantifiée, et mesurer le gain de sécurité sur données neuves.
## Limites
Synthétique ; bruit blanc ; ≠ qualification industrielle.
