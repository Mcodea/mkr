# Recette fonctionnelle Windows (WPF) — état déclaré

**Objet.** Établir, pour la version candidate, ce que la recette Windows **exécute réellement** (CI GitHub Actions, runner `windows-latest`, paquet autonome extrait) et ce qui **n'est pas exécuté**. Une ligne « exécutée » renvoie à une étape du workflow `.github/workflows/verify.yml` ; une ligne « non exécutée » est une lacune déclarée, pas un succès. Aucune de ces vérifications ne remplace la qualification sur poste d'utilisateur ni sur procédé.

| # | Fonction (mandat §7) | Exécutée par | Preuve / limite | Statut |
|---|---|---|---|---|
| 1 | Installation et premier démarrage | Étapes « Construire le paquet Windows autonome », « Archiver et extraire la distribution » puis lancement de `Mkr.Desktop.exe` par `transfer.ps1`, `history.ps1`, `acquisition.ps1`, `blocks.ps1` | Paquet **autonome (dossier/archive)**, sans programme d'installation ni signature de code ; runtime .NET (`--self-contained`) et Python 3.12 embarqués ; **le runner CI dispose toutefois du SDK .NET et de Python : le démarrage sur un poste qui en est dépourvu n'est pas démontré** ; **pas de poste utilisateur réel, pas de test de mise à jour sur une installation existante** | Partiel |
| 2 | Création de projet et d'étude | Smoke (SQLite + processus Python depuis .NET), `transfer.ps1` | Création, persistance, réouverture (migrations ≤ 12) | Exécutée |
| 3a | Import CSV | `test_csv_import.py`, Smoke, `transfer.ps1` (fixtures) | Virgule décimale, fuseau, doublons d'horodatage, empreinte SHA-256 | Exécutée |
| 3b | Import Excel | `tests/test_excel_import.py` (moteur) | **Pas de test d'interface Windows de l'import Excel** (sélecteur de fichier, feuille, colonnes) | Partiel — lacune déclarée |
| 4 | Acquisition et diagnostic | `acquisition.ps1` (S7 et Modbus de référence, lecture seule, enregistrement continu, refus d'adresse), `history.ps1` (recherche d'essais), tests d'interopérabilité | Serveurs de référence, **pas d'automate réel** ; capture réseau (A2 du kit) à faire sur banc | Exécutée (simulée) |
| 5 | Identification | `transfer.ps1` (comparaison FOPDT/SOPDT acceptée, relue depuis une nouvelle fenêtre), `history.ps1` (estimation + validation sur deux plages) | Données synthétiques ; pas de procédé réel | Exécutée (simulée) |
| 6 | Sélection du réglage | `transfer.ps1` (recommandation SIMC indisponible si retard < pas), `blocks.ps1` (réglage intégrateur, saisie obligatoire) | Objectifs Robuste/Équilibré/Performance non parcourus exhaustivement par l'interface | Partiel |
| 7 | Simulation comparative | Captures `screenshots.ps1`, `transfer.ps1` (transfert manuel → automatique) | Lecture humaine des captures requise ; pas de comparaison automatique pixel | Partiel |
| 8 | Validation | `blocks.ps1` (contrôle de dérive, essai déjà utilisé refusé, revue à deux identités, auto-revue) | — | Exécutée |
| 9 | Rapports | `tests/windows/verify_study_pdf.py` (PDF de fiche d'étude vérifié) | Contenu vérifié par motifs ; pas de relecture typographique | Exécutée |
| 10 | Enregistrement et réouverture | Smoke + `transfer.ps1` | Étude sans incertitude du retard (avant K-B) : consultable, **réglage refusé** (voir chaîne) | Exécutée |
| 11 | Erreurs et interruptions | `acquisition.ps1` (coupure, refus d'adresse), `blocks.ps1` (essai réutilisé refusé), Smoke (annulation de requête) | Pas d'injection de panne disque ni d'arrêt brutal du processus Python en cours de calcul | Partiel |
| 12 | Cohérence résultats ↔ graphiques ↔ messages ↔ paramètres exportés ↔ rapports | Smoke (contrats), `verify_study_pdf.py`, `test_user_codes.py` (aucun code technique nu), `test_i18n.py` (parité fr/en) | Cohérence graphique jugée sur **captures lues**, jamais par XAML | Partiel |

## Vérifications non exécutées (déclarées)
- Installation sur un poste Windows vierge **hors runner CI** (profil utilisateur standard, antivirus, absence de droits administrateur) ; mise à jour d'une installation existante ; désinstallation.
- Mise à l'échelle d'affichage 125 % / 150 %, écrans HiDPI, deux écrans ; lecteur d'écran.
- Import Excel par l'interface ; fichiers très volumineux ; encodages inhabituels.
- Perte brutale du processus Python au milieu d'un calcul long ; disque plein ; base SQLite verrouillée par un tiers.
- Communication avec un automate réel (Modbus/S7) : voir `protocole-qualification-physique.md`.

## Dépendances, migrations, distribution, licences
- Dépendances Python épinglées (`engine/requirements.txt` : numpy, scipy, openpyxl, et-xmlfile, tzdata) ; audit « No broken requirements found » à chaque run ; dépendances .NET restaurées et auditées (étape « Restaurer et auditer les dépendances »).
- Migrations SQLite : montée de version testée en Smoke (réouverture d'un projet ancien) ; pas de rétrogradation.
- Licences des composants embarqués : `docs/science/licences/` (à relire avant diffusion : composants tiers du paquet, polices, Python embarqué).
- **Aucune signature de code, aucun installateur MSI/MSIX** à ce jour : le paquet est une distribution autonome à copier ; un installateur signé est une condition de déploiement industriel, à décider par le client.

## Lecture
Cette recette est **logicielle** (simulée sur runner) : elle ne qualifie ni le procédé ni l'automate. Les lacunes ci-dessus sont des restrictions d'usage de la version candidate.
