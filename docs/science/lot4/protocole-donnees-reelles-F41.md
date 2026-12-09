# Protocole F41 — `exchanger.dat` fourni par l'utilisateur (2026-12-09)

**Pré-enregistré avant exécution de la chaîne sur ce fichier.** Mêmes règles que F40 (`protocole-donnees-reelles-F40.md`) et même évaluateur `tests/reference/real_data/evaluate_daisy_f40.py`, sans aucun paramètre modifié.

## Fichier
`exchanger.dat` (fourni comme issu de DaISy ; provenance, licence, nature mesurée/simulée, unités **non vérifiées**, site inaccessible), SHA-256 `cfb5a447fb573f87de33760e156cbf5da1f9802ae8a03a1b3c39ce8eb656fa6c`. 4 000 lignes, Δt = 1 s, 3 colonnes (t, col1 entre 0,1001 et 0,7, col2 entre 92,82 et 101,4).

## Inspection structurelle préalable (sans la chaîne)
col1 vaut 0,3 sur les 99 premières lignes puis change à **chaque** ligne (3 901 valeurs distinctes) : excitation aléatoire/pseudo-aléatoire continue, **aucun palier ni échelon isolé** hormis le palier initial de 99 lignes. MV = col1, PV = col2 (attribution présumée, non documentée).

## Lecture figée
Refus attendu au vu de la structure ; il est publié tel quel. Aucune retouche, aucun seuil changé, aucun palier fabriqué. Une acceptation, improbable, ne vaudrait que pour un même enregistrement.
