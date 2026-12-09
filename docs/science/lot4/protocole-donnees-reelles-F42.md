# Protocole F42 — identification ARX existante sur les fichiers DaISy fournis (2026-12-09)

**Pré-enregistré avant toute exécution.** Les fichiers de F40/F41 ont été refusés par la chaîne par échelons (autre méthode). Ici on évalue la voie **ARX déjà en production** (`identify_arx`, `arx 1.1.1`, excitation arbitraire, boucle ouverte, porte de validation : prédiction libre + blancheur + corrélation résidus/entrée), **sans aucune modification du moteur ni des critères**.

## Fichiers (provenance non vérifiée : site inaccessible, fichiers fournis par l'utilisateur)
`exchanger.dat` (cfb5a447…fa6c), `heating_system.dat` (3bfbe842…908bc), `cstr.dat` (0ffdda8a…b84d, simulation présumée). `distill2.dat` reste exclu (aucune entrée identifiable). Les TCLab F39 ne sont pas repris ici.

## Séparation apprentissage / validation (chronologique, figée avant calcul, aucune réorganisation)
| Fichier | Couples (MV→PV) | Apprentissage (lignes, 0-indexées incluses) | Validation |
|---|---|---|---|
| exchanger | col1→col2 | 0–1999 | 2000–3999 |
| heating_system | col1→col2 | 0–399 | 400–800 |
| cstr | col1→col3 puis col1→col2 | 0–3749 | 3750–7499 |
La validation n'est jamais utilisée pour estimer (le moteur le garantit : estimation sur l'apprentissage seul).

## Limite d'erreur `maximumRmse` (saisie obligatoire en production ; critère automatique étudié mais NON adopté)
Trois pratiques fixées d'avance, toutes rapportées, **aucune choisie après coup** : 5 %, 10 % et 20 % de l'étendue de la sortie de validation (pratique actuelle étudiée dans `protocole-critere-arx-automatique.md`). Information seulement : la limite 3σ̂ du module `arx_criteria` (non adopté) est calculée et rapportée.
`mvTolerance` = 0,01 ; `loop` = `open`.

## Lecture figée
- Publier, pour chaque couple et chaque limite : décision (accepté/refusé), motifs de refus, modèle retenu (ordres, retard, estimateur), erreur de simulation en validation, blancheur lag-1, corrélation d'entrée.
- Une acceptation signifie « un ARX bas ordre explique l'enregistrement de validation à la limite donnée », **pas** qualification ; sur `cstr` (simulation présumée) ce n'est pas une donnée expérimentale. Une acceptation à 20 % seulement n'est pas présentée comme concluante. Aucun seuil, aucun ordre, aucun découpage modifié après lecture. L'ARX n'est pas relié ici au réglage : la boucle recommandée exigerait la porte de validation existante et une conversion en modèle de réglage, hors périmètre de F42.
