# ADR 0010 — Diagnostic automatique des signaux (opération IPC `diagnose_signal`)

Statut : **moteur et contrat implémentés (revision 4), intégration C# et interface NON faites.** Décision liée à l'étape 4 du protocole directeur de validation (2026-11-28) et aux constats F-S01-1 à 4 (`docs/science/lot4/resultats-diagnostic-S01-ensemble-A.md`).

## Contexte
Le diagnostic de l'application ne compte que des faits descriptifs (valeurs manquantes ou invalides, horodatages, extrema). Sur des données réelles (S01), il ne détecte ni les pertes de capteur codées par un zéro valide, ni la saturation de la commande, ni l'incohérence entre horodatage et cadence. La bibliothèque `mkr_data_import.signal_quality` n'est appelée par aucun code et exige des seuils saisis.

## Décision
1. Nouvelle opération **`diagnose_signal`** (`CONTRACT_REVISION` 3 → 4, puis 5 pour les champs facultatifs `unit` et `limits`, additive : le client C# exige `MinimumContractRevision = 2`, aucun moteur existant n'est cassé).
2. Règles **sans seuil saisi**, fixées avant l'évaluation (`engine/signal_diagnosis.py`, v1.1.0 depuis l'amendement `docs/science/lot4/amendement-diagnostic-saturation-v1.1.md`) : séjour d'au moins 3 échantillons à une **limite physique connue** (déclarée, ou 0 et 100 pour l'unité « % », sinon *non évaluable*) (saturation ; la v1.0.0 utilisait l'extremum observé et donnait de fausses alertes sur les essais conçus : corrigé) ; saut aberrant (Z modifié > 3,5, Iglewicz & Hoaglin 1993) vers un extremum (perte de capteur *possible*) ; horodatages dupliqués et dispersion des pas (cadence).
3. **Lecture seule** : rien n'est supprimé, comblé ni modifié ; les valeurs manquantes restent des trous comptés ; les indices rapportés sont les lignes de données d'origine.
4. Le résultat est une **suspicion expliquée**, pas un verdict : l'identification (étape ultérieure) exclura ou signalera les fenêtres concernées ; l'utilisateur voit pourquoi et ce qu'il peut faire.

## Preuves et limites
Rappel 100 % des 9 812 pertes de capteur annotées dans S01 (ensembles B et C, règles figées avant), précision ≈ 99 %. Saturation : **aucune fausse alerte** sur échelon synthétique, séquence pseudo-aléatoire, S03 et S04 (v1.1.0) ; une vraie saturation à 100 % est détectée. (L'affirmation de la v1.0.0 « bornes retrouvées sans limite saisie » est retirée.) **Un seul banc, une seule convention de codage** : la généralisation n'est pas démontrée. Niveau de qualification : 4 sur un banc, **non intégré à l'application**.

## Reste à faire
**Fait (tranche 1)** : client C# (`ICsvEngine.DiagnoseAsync`), restitution dans le parcours Diagnostic avec raison et action, tests Windows et capture. **Reste** : transmettre les limites d'actionneur déjà saisies pour le réglage (`limits`), exclusion des fenêtres saturées avant identification. Aucun de ces points n'est fait ; l'ADR sera mis à jour à chaque tranche.

## Retour arrière
Retirer l'opération de `OPERATIONS` et le module : aucune donnée persistée ne dépend d'elle.
