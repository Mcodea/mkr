# ADR 0014 — Journal persistant d'événements d'essai

Statut : **tranches 1 et 2 faites (CI Windows 81f9bb2 success), tranche 3 : moteur d'acquisition branché (rappel `trialEvent`), branchement de la fenêtre d'acquisition à faire** (aucune modification de l'interface à ce stade). Origine : `docs/science/lot1/DOSSIER.md` (critère 8 : « une étude interrompue puis rouverte retrouve ses données brutes et son journal d'événements ») ; écart n°3 de `docs/science/lot1/AUDIT-ECARTS-2026-12-05.md`.

## Contexte
Le moteur d'acquisition enregistre aujourd'hui des statistiques (trous, dépassements de créneau) dans le résultat d'une capture, mais **aucun journal d'événements d'essai n'est persistant** : démarrage, échelon détecté, saturation, changement de mode, perte de communication, interruption et reprise ne survivent pas à la fermeture de l'application. Une étude interrompue puis rouverte ne peut pas être reconstituée ni auditée. Le journal d'audit existant (`audit_events`, migration 10) trace des **actions de l'utilisateur** ; il ne doit pas être mélangé avec des **faits de procédé** horodatés à la source.

## Décision
1. **Table distincte `trial_events`, migration SQLite 13, additive** (aucune table existante modifiée). Colonnes : `project_id`, `session_id` (une session d'acquisition ou d'essai), `sequence` (entier croissant **par session**, sans trou), `kind`, `source_time` (horodatage de l'événement tel que mesuré), `recorded_at` (horodatage d'enregistrement), `detail` (JSON structuré, jamais du texte localisé), `previous_hash`, `hash`. Clé primaire `(session_id, sequence)`.
2. **Ajout seul** : déclencheurs refusant `UPDATE` et `DELETE` (comme la migration 10) et **chaîne de hachage SHA-256** par session (champs préfixés par leur longueur, genèse commune avec `AuditHash`). Une vérification (`Verify`) détecte toute modification, suppression ou insertion hors séquence.
3. **Types d'événements (liste fermée, versionnée)** : `session_started`, `step_detected`, `saturation_entered`, `saturation_left`, `mode_changed` (manuel/auto, valeur lue, jamais écrite), `communication_lost`, `communication_restored`, `interrupted`, `resumed`, `session_ended`. Un type inconnu est refusé à l'écriture et signalé (jamais ignoré) à la lecture.
4. **Détail structuré par type** : par exemple `step_detected` porte l'instant, l'amplitude et la méthode de détection avec sa version ; `communication_lost` porte la durée et la cause (code) ; `interrupted` porte la dernière séquence d'échantillon brute enregistrée, de sorte que la reprise sache où continuer sans recouvrement ni trou silencieux.
5. **Reprise** : à la réouverture, `resumed` est ajouté à la **même** session avec la séquence d'échantillon reprise ; les données brutes déjà archivées ne sont jamais réécrites. Une session sans `session_ended` et sans `interrupted` est considérée **interrompue anormalement** (arrêt brutal) et reçoit un `interrupted` de reconstitution, marqué comme tel, au premier accès.
6. **Lecture seule vers l'automate inchangée** : le journal ne consigne que des lectures ; aucune écriture n'est introduite dans les contrats de communication (critère 9, test existant conservé).
7. **Échec d'écriture jamais avalé** : si un événement ne peut pas être enregistré, l'appelant le sait (comme `IAuditLog.Record`) ; l'acquisition affiche l'erreur plutôt que de poursuivre sans trace.
8. **Aucun effet sur l'interface dans cette ADR** : l'affichage du journal (volet Données / Diagnostic) n'est pas décidé ici et exigera une autorisation et des captures.

## Alternatives écartées
- **Réutiliser `audit_events`** : mélange actions utilisateur et faits de procédé, clé `(project_id, sequence)` sans notion de session, volumétrie et rétention différentes.
- **Fichier texte à côté de la base** : pas d'intégrité vérifiable, perte lors d'une copie de projet.
- **Stocker les événements dans les métadonnées de la capture** : réécriture d'un enregistrement existant, perte possible si l'application s'arrête avant la fin de la capture.

## Plan par tranches
- **Tranche 1** : modèle pur dans le cœur (`TrialEvent`, types fermés, empreinte, vérification de chaîne) ; tests exécutables sous Linux (`tests/Mkr.Orchestration.Tests`), mutation vérifiée.
- **Tranche 2** : migration 13 (additive), `ITrialEventLog` dans `SqliteProjectStore`, test de migration depuis 8–12 (extension de `MigrationChecks`), test de réouverture d'une session interrompue.
- **Tranche 3a (faite)** : `PlcAcquisition.CaptureAsync` publie, par un rappel optionnel `trialEvent`, `session_started`, `communication_lost` (jamais pour un simple dépassement de créneau), `communication_restored`, `mode_changed` (mode lu, jamais écrit), puis `interrupted` (arrêt opérateur) ou `session_ended` (autres arrêts, avec la cause) ; un échec du rappel n'est jamais avalé ; `TrialJournalSession` (liaison à une session, reprise avec reconstitution d'un arrêt brutal). 6 contrôles dans `tests/Mkr.Communication.Tests`, mutation vérifiée.
- **Tranche 3b (à faire)** : branchement de `AcquisitionWindow` (création d'une session par capture, reprise) ; conduite à tenir si le journal ne peut pas être écrit (arrêt de la capture avec message : un texte d'erreur FR/EN à ajouter, à valider) ; `step_detected`, `saturation_entered/left` proviennent de l'analyse des données (diagnostic moteur), pas de l'acquisition : à brancher séparément ; affichage du journal : autorisation requise.

## Conséquences et risques
- Volumétrie : un événement par transition, pas par échantillon ; aucune croissance proportionnelle à la durée d'un essai.
- L'horodatage source dépend de l'horloge de l'automate ; un écart avec l'horloge locale est consigné, jamais corrigé silencieusement.
- Ce journal **ne qualifie rien** : il rend un essai auditable et repris sans perte ; il ne prouve ni la qualité des données ni l'aptitude du procédé.

## Retour arrière
Tranche 1 : retirer le fichier du cœur. Tranche 2 : restaurer la sauvegarde préalable (déjà automatique) ; un MKR antérieur refuse `user_version = 13`.
