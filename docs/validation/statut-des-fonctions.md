# Statut des fonctions d'ORIAS (version candidate)

Quatre statuts, jamais mélangés avec « validé » ou « qualifié » : **opérationnelle** (accessible dans l'interface, vérifiée par la CI sur simulation/serveurs de référence) · **expérimentale** (implémentée, non validée, non offerte comme fonction de production) · **non implémentée** (absente) · **non qualifiée** (aucune fonction d'ORIAS n'est qualifiée industriellement : la qualification physique n'a pas eu lieu, voir `protocole-qualification-physique.md`). La colonne « Preuve » renvoie à `matrice-qualification-candidate.md` ; un document ne vaut pas satisfaction d'une exigence.

| Fonction | Statut | Accès | Preuve / limite |
|---|---|---|---|
| Import CSV (virgule décimale, fuseau, doublons), empreinte, qualité, diagnostic de signal | Opérationnelle (simulée/synthétique) | Interface, onglet Données | Tests moteur + `transfer.ps1` ; jeux annotés S01 |
| Import Excel | Opérationnelle côté moteur ; **interface non testée** | Interface | `test_excel_import.py` ; lacune déclarée dans `recette-windows.md` |
| Acquisition Modbus TCP / S7 en **lecture seule**, lacunes tracées, mode manuel/auto lu | Opérationnelle sur serveurs de référence ; **non vérifiée sur automate réel** | Interface | `acquisition.ps1`, interopérabilité ; capture réseau A2 à faire sur banc |
| Enregistrement continu (« historien ») | Opérationnelle sur serveurs de référence | Interface | `acquisition.ps1` ; **n'alimente pas le journal des événements d'essai** |
| Journal des événements d'essai (ADR 0014) | Opérationnelle (lecture seule) ; types `step_detected` et `saturation_*` **réservés, non produits** | Menu Projet | `acquisition.ps1` ; pas d'export |
| Journal d'audit chaîné, revue à deux identités | Opérationnelle | Interface | `blocks.ps1`, Orchestration |
| Identification boucle ouverte FOPDT / SOPDT / Broïda / intégrateur (IPDT), incertitudes, comparaison de familles | Opérationnelle ; **validée sur simulation seulement** | Interface | Campagnes F-série ; aucune donnée expérimentale conforme à la chaîne (voir `registre-jeux-de-donnees.md`, F38) |
| Porte de validation (accepter/refuser/s'abstenir) | Opérationnelle ; le refus est un résultat | Interface | Smoke, moteur ; études anciennes sans incertitude du retard : **réglage refusé** |
| Réglage guidé SIMC (Robuste/Équilibré/Performance), PI optimisé, PID, intégrateur | Opérationnelle ; **Performance sans marge** (restriction d'usage) | Interface | F36c/N36/N37/F37 ; texte d'aide de l'objectif, guide utilisateur §« Objectif de réglage », matrice §3–4 |
| Simulation nominale et défavorable, transfert manuel → automatique | Opérationnelle ; sans limite de vitesse d'actionneur dans les performances nominales (signalé) | Interface | `transfer.ps1`, captures |
| Conversion de blocs constructeur (PI_B, PIDFF, PID_INT, PID_Compact V2/V3) | Opérationnelle ; valeurs « **non qualifiées** » | Interface | `blocks.ps1` ; E0–E7 sur banc non réalisés |
| Contrôle de dérive du modèle validé | Opérationnelle (simulée) | Interface | `blocks.ps1` |
| ARX (MISO) et réglage depuis l'ARX | Opérationnelle sous porte de validation ; critère automatique ARX **rejeté** | Interface | Matrice ; S04 |
| **Identification en boucle fermée** (opération `identify_closed_loop`) | **Expérimentale** : règle G **non adoptée** (F7), 0 acceptation sur S01 ; **aucun chemin d'interface**, avertissements `closed_loop_experimental` et `validated_on_simulation_only` | Moteur (IPC) seulement | `resultats-boucle-fermee-F6/F7.md`. Exigence « identification en boucle fermée » **non satisfaite** pour la production |
| Assistance aux essais (conception d'essai guidée par l'interface) | **Partielle** : détection d'essais exploitables et conseils de la porte ; pas d'assistant de conception d'essai complet | Interface | À planifier |
| Rapports | Opérationnelle : fiche d'étude PDF vérifiée par motifs | Interface | `verify_study_pdf.py` ; pas de relecture typographique |
| Installateur MSI | Opérationnelle sur le runner CI ; **non signé** | Artefact CI | `installateur-windows.md` |
| Communication industrielle en écriture / commande d'automate | **Non implémentée, par conception** (lecture seule) | — | Exigence de sécurité |
| Qualification industrielle, signature de code, essai sur installation | **Non réalisés / non qualifiée** | — | Jalon humain distinct |

Règle de lecture : une fonction « opérationnelle » est **testée sur simulation ou serveurs de référence** ; cela ne dit rien de sa fiabilité sur un procédé réel.
