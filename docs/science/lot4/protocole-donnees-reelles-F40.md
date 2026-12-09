# Protocole F40 — fichiers DaISy fournis par l'utilisateur (2026-12-09)

**Pré-enregistré avant toute exécution de la chaîne sur ces fichiers.** Suite de F38 et F39 (0 acceptation sur données réelles).

## Provenance (limites)
Trois fichiers `.dat.gz` fournis par l'utilisateur (le site `homes.esat.kuleuven.be` n'est pas joignable depuis l'environnement : TLS coupé), présentés comme issus de DaISy (KU Leuven). **Je n'ai pas pu vérifier l'origine, la licence ni la description officielle** (nature simulée ou mesurée, unités, colonnes). Empreintes SHA-256 des fichiers décompressés : `heating_system.dat` 3bfbe842…1908bc ; `cstr.dat` 0ffdda8a…6b84d ; `distill2.dat` 837cc624…fd5a3 (empreintes complètes dans les résultats). Aucune ligne n'est retouchée.

## Inspection structurelle préalable (aucune exécution de la chaîne)
- `heating_system.dat` : 801 lignes, Δt = 2 s, 3 colonnes (t, u, y). u prend 6 niveaux : 9 → 4 (ligne 200) → 8 (400) → 3 (500) → 7 (600) → 6 (700), donc 5 échelons ; les paliers durent 400 s puis 200 s. Les pentes de y en fin de palier (0,02 à 0,13 °C·s⁻¹ si l'unité est le °C, inconnue) montrent qu'**aucun palier ne semble atteindre le régime établi** avant l'échelon suivant. Le premier palier ne commence pas au repos (y monte dès la ligne 1).
- `cstr.dat` : 7 500 lignes, Δt = 0,1 s, 4 colonnes (t, col1, col2, col3). col1 est constante par blocs de 10 lignes (750 niveaux : excitation aléatoire par blocs, pas des échelons isolés) ; col2 et col3 sont lisses, sans bruit apparent (7 500 valeurs distinctes) : **forte présomption de simulation**, à confirmer.
- `distill2.dat` : 251 lignes, Δt = 1 s, 7 colonnes (t + 6) ; **toutes** les colonnes varient à chaque ligne, aucune n'est constante par paliers. L'attribution entrée/sortie n'est pas documentée ici.

## Décisions de périmètre (figées)
- `distill2.dat` : **exclu avant calcul** (aucune entrée identifiable, aucune échelon ; inventer l'attribution serait fabriquer une hypothèse).
- `cstr.dat` : évalué comme **simulation présumée** (≠ donnée expérimentale) : MV = col1, PV = col3 puis PV = col2 (deux couples, déclarés ici avant calcul). Résultat consigné comme « simulation », jamais comme preuve sur données réelles.
- `heating_system.dat` : MV = col u, PV = col y.

## Mode opératoire (identique à F39, sans paramètre ajusté)
1. Lecture sans retouche ; temps = colonne 0 en secondes, origine UTC arbitraire pour la lecture seulement. Tolérance d'entrée MV = 0,01.
2. Fenêtre de ligne de base : de la ligne 0 à la veille du **second** changement de MV (règle F39). Tolérance PV = `suggest_pv_tolerance` ; refus du moteur ⇒ résultat « refus : ligne de base insuffisante », arrêt.
3. `find_steps` (production) ; toutes les paires proposées sont évaluées : `suggest_criteria` puis `compare_families` sur les familles Integrateur, FOPDT, IntegrateurInertie, SOPDT. Aucune valeur saisie, aucun seuil modifié, aucune paire choisie à la main.
4. Contrôle de confusion Q2 : sans objet (aucune seconde entrée connue).

## Lecture (figée)
Un refus motivé est un résultat publié. Une acceptation ne vaudrait que pour une paire d'un même enregistrement (pas campagne indépendante, pas qualification). Pour `heating_system`, un refus pour « palier non établi » serait la conclusion attendue au vu de l'inspection ; elle n'est pas modifiée par le protocole.
