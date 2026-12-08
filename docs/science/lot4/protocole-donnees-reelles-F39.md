# Protocole F39 — enregistrements TCLab à plusieurs échelons (recherche demandée le 2026-12-08)

**Pré-enregistré avant tout calcul de la chaîne sur ces fichiers (2026-12-08).** Suite de F38 (enregistrements publiés sans plateau ni échelons multiples : refus justifiés).

## Source retenue
- **Zenodo 24168803** (L. Angel, *Data and code for: Gradient-based tuning of FOPID controllers…*, **données CC BY 4.0**, code MIT). Fichier `tclab-fpinn-fopid-v1.0.0.zip` (MD5 officiel `1d3bad6bbea0cc9016cc3c29b131ecca` = MD5 calculé). Dossier `data/NB01_kit_20261106/NB01_out/` : enregistrements **bruts** en boucle ouverte d'un kit TCLab (firmware 2.0.1, Arduino Leonardo), température ambiante mesurée « avec le kit froid » (27,97 °C), temps d'attente avant essai et durée documentés dans `metadatos_kit.json`. Valeurs de température sur la grille du convertisseur (0,032–0,033 °C) : mesures brutes.
- Inspection préalable (structure seulement, aucune exécution de la chaîne) : `expA.csv` (2 710 lignes, ≈ 1 s) : Q1 = 0 (10 s) → 35 % → 55 % (t = 910 s) → 15 % (t = 1 810 s), Q2 = 0 ; `expC.csv` (3 600 lignes) : excitation à plusieurs niveaux, 25 changements de Q1 ; `expB.csv` : échelons sur Q2 seulement ; `expA_cortado_*.csv` : tentative interrompue, **écartée par les auteurs, donc par nous**.
- **Écartés avant calcul** : `expB.csv` (entrée Q2, hors du couple Q1 → T1 de la chaîne) ; `experiment_siso_model_validation.csv` de Zenodo 24286966 (Goubej et al.) : résolution de température 0,49 °C (grille non TCLab brute), Q1 et Q2 modifiés ensemble (70 % / 30 % à 500 s) : multivariable, non adapté à la chaîne mono-entrée.

## Mode opératoire (figé, sans paramètre réglé sur les résultats)
1. Lecture : colonne `time` (secondes écoulées) placée sur une origine UTC arbitraire pour la lecture seulement, valeurs publiées inchangées ; MV = `Q1`, PV = `T1`. Tolérance d'entrée 0,01 (Q1 en pas de 0,1 % ou plus). Aucune ligne n'est retouchée.
2. Contrôle de confusion (fait sur les données, avant la chaîne) : pour chaque fenêtre candidate, `Q2` doit être constant ; sinon la fenêtre est **exclue par protocole** et le fait est consigné.
3. Tolérance de mesure du PV : **proposée par le moteur** (`suggest_pv_tolerance`, G(n, α) × écart-type de la ligne de base) sur la fenêtre du premier échelon ; si le moteur refuse (plateau trop court), le résultat est « refus : ligne de base insuffisante » et on s'arrête.
4. Recherche des essais : `find_steps` (opération de production) avec ces tolérances ; paires proposées par le moteur, sans choix manuel ; la meilleure paire du moteur est évaluée, puis toutes les autres paires listées.
5. Décision : `suggest_criteria` (critères par défaut du moteur, **aucune valeur saisie**), puis `compare_families` sur les deux fenêtres de la paire. Sont publiés : décision, familles acceptées/refusées, motifs, paramètres et incertitudes, `fit_*` éventuels.
6. `expC.csv` : mêmes règles ; les fenêtres où Q2 varie sont exclues (point 2).

## Lecture (figée)
- Un refus motivé est un résultat publié, pas un échec ; aucune relaxation de seuil, aucun plateau ajouté, aucun fichier édité.
- Une acceptation ne vaudrait **que** pour une paire de fenêtres d'**un même enregistrement** (même session, même kit) : ce n'est pas une validation sur campagne indépendante, et jamais une qualification. Elle serait la première observation d'acceptation sur données réelles du banc, à confirmer par le protocole physique.
- Données CC BY 4.0 : attribution `L. Angel (2026), Zenodo 10.5281/zenodo.24168803` ; les valeurs brutes ne sont pas versionnées, seules les empreintes et les chiffres de résultat le sont.
