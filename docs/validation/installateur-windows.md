# Installateur Windows ORIAS (version candidate, **non signé**)

**Statut : conçu et testé sur le runner CI (`windows-2025`) ; non signé ; non essayé sur un poste utilisateur réel.** Pour la recette interne uniquement. La distribution portable (`MKR-Windows-x64.zip`) est conservée à l'identique.

## Ce que fournit l'installateur
- Un paquet **MSI x64** (WiX 5.0.2, source `installer/ORIAS.wxs`) construit à partir du même paquet autonome que la distribution portable (runtime .NET et CPython 3.12 embarqués, moteur, catalogues) : **aucun Python, Visual Studio ni environnement de développement à installer**.
- Installation **par utilisateur**, conçue pour ne pas exiger de droit administrateur, dans `%LOCALAPPDATA%\Programs\ORIAS` ; raccourci du menu Démarrer ; entrée « Applications installées » (icône ORIAS, commentaire « non signée, non qualifiée »).
- **Mise à niveau** (même `UpgradeCode`) : l'ancienne version est remplacée ; **rétrogradation refusée** avec message explicite ; réinstallation de la même version acceptée.
- **Désinstallation** : programme et raccourci retirés.
- **Projets et données de l'utilisateur** : dans `%LOCALAPPDATA%\MKR` (base SQLite, imports), **hors du dossier d'installation** ; ni l'installation, ni la mise à niveau, ni la désinstallation n'y touchent (contrôlé par empreinte SHA-256 d'un fichier témoin). La désinstallation ne supprime pas les projets : à l'utilisateur de les archiver ou supprimer.

## Ce que la recette CI vérifie (`tests/windows/installer.ps1`, workflow `installateur.yml`)
1. Poste vierge → installation silencieuse ; présence de l'exécutable, du Python embarqué, du moteur, du raccourci, de l'entrée de désinstallation.
2. Démarrage de l'application installée avec un `PATH` réduit aux dossiers système (ni Python ni `dotnet` trouvés par `PATH`) : fenêtre « ORIAS » obtenue.
3. Réinstallation de la même version ; **mise à niveau** vers la version suivante (version affichée modifiée, données intactes par empreinte) ; nouveau démarrage.
4. Rétrogradation refusée, version installée inchangée.
5. Désinstallation : exécutable, raccourci, entrée retirés ; données de l'utilisateur intactes.
**Résultat réel (run 48143106073, commit c0b8605)** : installation propre, démarrage (fenêtre « ORIAS — Espace projets »), mise à niveau 0.9.5 → 0.9.6 avec données intactes, rétrogradation refusée (code 1603), désinstallation avec 0 fichier résiduel : **réussi**. Les journaux `msiexec /l*v` et les MSI sont conservés comme artefact `ORIAS-installateur-MSI-NON-SIGNE` avec les empreintes SHA-256.

## Limites déclarées
- **Droits** : la recette CI s'exécute avec un compte administrateur ; l'installation **sans** droit administrateur (profil standard) n'est **pas démontrée**. Lors de la recette, l'entrée « Applications installées » a été écrite sous HKLM (installation par utilisateur lancée depuis un compte élevé) : comportement à revérifier avec un compte standard.
- **Aucune signature de code** : Windows SmartScreen/antivirus signaleront un éditeur inconnu. Ni signature ni certificat factices. Une signature (certificat de signature de code, horodatage) sera à appliquer sur le MSI **et** les exécutables avant tout déploiement client.
- Le runner CI possède déjà .NET et Python : l'indépendance vis-à-vis du `PATH` est contrôlée, mais **l'absence totale de ces outils sur la machine n'est pas démontrée**. Poste vierge réel, profil sans droits, antivirus d'entreprise, HiDPI : non testés.
- Dossier d'installation : des fichiers générés à l'exécution (ex. `__pycache__`) peuvent subsister après la désinstallation ; le nombre est consigné par la recette (non bloquant).
- Aucune validation ICE explicite n'est lancée (`wix msi validate` non exécuté) : l'installation réelle est contrôlée par la recette.
- La version MSI (`0.9.<n° d'exécution CI>`) est un numéro de build de recette, pas un numéro de version produit.
- Installation par machine (tous utilisateurs), déploiement par GPO/Intune, MSIX, mise à jour automatique : **non réalisés**.
