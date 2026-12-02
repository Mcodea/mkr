# Protocole pré-enregistré — aptitude estimée sous bruit coloré, ligne de base de 100 points (F10b) — v1.0, 2026-12-02, AVANT le code et l'exécution

Motif : F10 (`resultats-aptitude-bruit-colore-F10.md`) : avec 20 points de ligne de base, la porte sensible au bruit (W9b) n'est pas active (≥ 40 points requis) : D0 s'abstient partout et E2 est seul en jeu. F10b mesure la combinaison réelle porte G1E + E2 contre D0 lorsque la ligne de base permet l'estimation du bruit.
## Données
Identiques à F10 (banc `run_fitness5.py`, plantes, φ ∈ {0,5 ; 0,9}, SNR ∈ {50, 200}, tolérance 3 σ) sauf : **ligne de base de 100 points** avant le palier ; indices **29000–29049** ; graine (plante, φ×100, SNR, indice, 113) inchangée. 1 000 cas.
## Critères (figés ; identiques à F10 : S1 sécurité de E2 (tous cas ; voie « apte »), S2 non-régression (couverture E2 − D0 borne inf. ≥ −1 pt ; inaptes E2 − D0 borne sup. ≤ +0,5 pt), S3 information)
**Décision** : si satisfaits, E2 confirmé avec la porte sensible au bruit ; sinon E2 est restreint par un nouveau protocole. Aucun seuil modifié après lecture.
## Limites
Celles de F10.
