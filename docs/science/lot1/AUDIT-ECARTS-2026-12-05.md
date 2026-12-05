# LOT 1 — audit des écarts au dossier (2026-12-05)

Méthode : recherche dans `src/` et `tests/` (lecture du code, **aucune exécution, aucune capture**). Les points « présent » indiquent que le code existe, pas qu'il est qualifié ni qu'il couvre le critère en entier. Référence : `DOSSIER.md` (critères d'acceptation 1 à 10).

| Exigence du dossier | Constat | Écart |
|---|---|---|
| Contrats C#↔Python versionnés, refus d'un moteur incompatible (critères 1–2) | IPC versionné, contrôle de version (LOT 1 « contrat IPC fait » au registre) | à re-vérifier : test de cohérence liste des opérations ↔ contrat |
| Dépendances et invalidation, résultat obsolète (critère 3) | `Dependencies.cs` : empreintes, `ProjectConfiguration`, `ResultNode`, `ValidationProof` ; `ObsoleteModels` dans `StudyJourney` (ADR 0009) | « un test par arête du graphe » non vérifié ; **portée : modèles** (autres résultats : à contrôler) |
| Statuts d'étape (cahier §26 : 8 statuts + provisoire/définitif) | `StepState` = **{Done, Ready, Blocked}** seulement | **ÉCART** : Non commencé / En cours / À compléter / À vérifier / Validé pour le domaine étudié / Non applicable / Résultat obsolète / provisoire-définitif non implémentés comme états d'étape |
| Migrations SQLite (critère 4) | schéma v12, `PRAGMA user_version`, sauvegarde avant migration (`BackupBeforeMigration`), refus d'une version supérieure (smoke : `user_version = 99`) | **ÉCART** : le smoke ne teste que la migration depuis v1 ; **pas de jeu de projets v8–v11** versionné comme exigé |
| Traçabilité des recommandations (critère 5) | versions Python/numpy/scipy enregistrées avec l'étude (`Identification.cs`) | période du régulateur : présente côté réglage (`SamplePeriodSeconds`) ; stockage dans la fiche de boucle et historique sans écrasement **non vérifiés** |
| Fiche d'étude (limites d'exploitation, durée maximale d'essai, conditions d'interruption saisies par l'humain, mode d'identification) | `StudySheet.cs` exporte une « fiche de mise au point » PDF | **ÉCART probable** : la fiche d'étude du dossier (saisie validée par l'humain) n'est pas identifiée dans le code |
| Journal d'événements d'essai persistant (critère 8) | aucune occurrence de journal d'événements d'essai dans `src/` | **ÉCART** : absent |
| Règles scientifiques hors des vues (TrendReader, FIT/RMSE/R²/IAE recalculés dans l'interface) | non audité ici | à auditer |
| Qualification « À vérifier » tant que le verdict LOT 2 n'existe pas (critère 6) | non audité ici | à auditer |

## Conclusion
Le registre (« statuts, invalidation, traçabilité, migrations, fiche d'étude, journal d'essai à faire ») est **périmé en partie** : invalidation, empreintes, sauvegarde avant migration et versions des bibliothèques existent. Les **écarts réels** retenus : (1) statuts d'étape à 3 états au lieu de 8 + provisoire/définitif ; (2) pas de jeu de projets v8–v11 ni de test de migration correspondant ; (3) pas de journal d'événements d'essai ; (4) fiche d'étude saisie par l'humain non identifiée. Aucun n'est corrigé par ce document ; chacun exige un protocole ou une ADR avant code, sans modifier l'interface validée sans autorisation (les statuts affectent l'affichage).
