# Résultats — aptitude estimée, itération 2 (F9b, protocole `protocole-aptitude-estimee-F9b.md` + addendum 1) — 2026-12-01

Exécution complète du protocole figé (indices 25000–25099 ; P1, P2, P3, P5, P6 × SNR 20/50/200 × 100 = 1 500 cas ; **0 plantage**, 0 doublon, 126 cas sans critères de validation calculables ; banc corrigé). Données : `donnees-recourse/f9b-aptitude-estimee.jsonl.gz` ; chiffres : `resultats-aptitude-estimee-F9b.json`.

## Verdict : méthode E2 ADOPTÉE (S1, S2a, S2b, S3 satisfaits) ; V0 « SOPDT » non démontrée faute d'effectif
| Critère | Résultat | Seuil | |
|---|---|---|---|
| V0 inaptes de D0, toutes recommandations | 1/836 = 0,12 % [0,003 ; 0,66] | borne sup. ≤ 1 % | satisfait |
| **V0 inaptes de D0 parmi les recommandations SOPDT** | **0/188** = 0 % [0 ; **1,94**] | borne sup. ≤ 1 % | **non démontré** (aucun inapte observé ; 188 cas ne permettent pas une borne ≤ 1 % : il en faut ≥ 299 sans échec) |
| S1 inaptes de E2, tous cas | 1/1 220 = 0,08 % [0,002 ; 0,46] | borne sup. ≤ 1 % | satisfait |
| S1 inaptes de E2, voie « apte » | **0/443** [0 ; 0,83] (variation estimée médiane 2,8 %) | borne sup. ≤ 1 % | satisfait |
| S2a couverture P2/P3/P6 à SNR 200 : E2 − D0 | +59,4 pt [+53,6 ; +65,2] (D0 40,6 % → E2 100 %) | borne inf. ≥ +20 pt | satisfait |
| S2b couverture P5 faible : E2 − D0 | +89,6 pt [+83,3 ; +94,8] (D0 0 % → E2 89,6 %) | borne inf. ≥ +20 pt | satisfait |
| S3 P1 : couverture ; inaptes | +1,8 pt [+0,4 ; +3,2] ; inaptes ±0 | ≥ −1 pt ; ≤ +0,5 pt | satisfait |
Information : temps de réponse E2/D0 (cas communs, n = 835) médiane 1,00 ; états des familles (toutes familles, tous cas) : compatible 1 244, données insuffisantes 1 327, apte 847, inapte 197.

## Lecture
1. **La variation entre les deux essais indépendants corrige le défaut de F9** : les 4 réglages inaptes de P5 à κ négatif disparaissent (0/443 par la voie « apte »), sans perdre le bénéfice : couverture des ordres supérieurs à SNR 200 de 41 % à 100 %, des non-linéarités faibles de 0 % à 90 %.
2. **Le seul réglage inapte de E2 (P1, SNR 20, indice 25096, FOPDT « compatible ») est le même que celui de la chaîne actuelle D0** : il ne passe pas par l'estimation de variation (réglage sans variation) ; c'est la limite de la chaîne par défaut, déjà connue (1/836 observés).
3. **Vérification de la chaîne actuelle (erratum)** : après correction du banc, aucun réglage inapte parmi les 188 recommandations SOPDT de D0 ; la borne supérieure à 1,94 % tient à l'effectif, pas à un échec. Ce résultat **ne confirme ni n'infirme** formellement W9b/F3 pour le SOPDT : ces décisions restent en vigueur (aucun contre-exemple), mais la preuve formelle à 1 % reste à compléter par une étude d'effectif ≥ 300 recommandations SOPDT (tâche inscrite au registre ; données F9b déjà exploitables comme première part, à mutualiser).
4. Coût : 1 327 états « données insuffisantes » signalent un manque de données à compléter (essais plus longs, amplitude, répétitions) au lieu d'un refus muet.
## Limites
Synthétique ; bruit blanc ; une seule non-linéarité (P5) ; variation inter-essais estimée sur deux essais ; V0 SOPDT non démontrée à 1 % ; aucune donnée réelle ; ≠ qualification industrielle.
