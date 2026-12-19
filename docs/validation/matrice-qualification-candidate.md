# Matrice de qualification de la version candidate (par exigence) et bilan des campagnes

**Révision de référence :** branche `claude/science-engine-dev` (ce document est mis à jour à chaque jalon ; état 2026-12-07 soir). **Aucun pourcentage de fiabilité ou d'avancement n'est donné.** Légende des statuts : *Conçue · Implémentée · Testée (logiciel) · Validée sur simulation (synthétique) · Validée sur données réelles · Qualifiée sur procédé*. **Aucune ligne n'atteint « Qualifiée sur procédé »** : cela exige le protocole `protocole-qualification-physique.md`, non exécuté.

## 1. Matrice par exigence

| Exigence (réf.) | Fonction | Méthode de vérification | Attendu | Observé | Preuve reproductible | Limite | Statut |
|---|---|---|---|---|---|---|---|
| SYS-001/002 | Moteur Python indépendant, contrat IPC v1 | Tests de contrat Python + processus depuis .NET (Smoke) + CI Windows | Requêtes valides acceptées, invalides rejetées | Satisfait à chaque run vert | `engine/test_ipc_contract.py`, `tests/Mkr.Smoke`, workflow `verify.yml` | Un seul poste CI ; pas de poste utilisateur | Testée |
| DATA-001/002 | Import CSV/Excel, empreinte, qualité, diagnostic (saturation, perte de capteur, cadence) | Tests synthétiques + bancs annotés (S01) | Aucune correction silencieuse ; pertes détectées | Rappel 100 % sur 9 812 pertes annotées (B+C), précision ≈ 99 % (`matrice-de-qualification.md`) | `docs/science/lot4/resultats-diagnostic-automatique-S01-BC.md`, `tests/test_csv_import.py`, `tests/test_excel_import.py` | Pertes codées par valeur et incohérences horodatage/cadence non toutes détectées ; import Excel **non testé par l'interface Windows** | Validée sur simulation / données annotées (un banc) |
| COM-002/003/004 | Acquisition Modbus/S7 **en lecture seule** | Trames vérifiées, serveurs de référence (pymodbus, Snap7), tests de panne | Aucune écriture ; mapping, ordre des octets, lacunes tracées | Satisfait sur serveurs de référence | tests d'interopérabilité (étape CI « acquisition en lecture seule »), `acquisition.ps1` | **Capture réseau sur automate réel (A2) et CPU réelles non faites** | Testée (simulée) |
| SCI-001 | Identification FOPDT/SOPDT/intégrateur/IPDT, incertitudes | Campagnes synthétiques à vérité connue, validation hors échantillon | Erreurs et refus quantifiés | Voir bilan §2 | `docs/science/lot4/resultats-*.md`, `donnees-recourse/` | Synthétique ; données réelles : extraits (TCLab) en régression seulement | Validée sur simulation |
| Porte de validation 1.3.0 | Décision accepter/refuser avant tout réglage | Tests moteur + C# (`RequireAcceptedForTuning`) + Smoke | Aucun réglage sans validation acceptée ; étude sans incertitude du retard : refus | Satisfait ; **chemins anciens** (`calculate_pi`, `calculate_simc_pid`, `calculate_integrator_pi`) gardés côté C# | `IdentificationWorkspace.cs`, `tests/Mkr.Smoke` (nouvelle assertion), `engine/mkr_engine.py` (`recommend_model_not_validated`) | Depuis 2026-12-08 la preuve `modelValidation` est **liée au modèle réglé** (`modelDigest` SHA-256 recalculé par le moteur ; vecteurs communs C#/Python testés) : un drapeau copié d'une autre étude ou périmé est refusé. **Ce n'est pas une authentification** : un client capable de lancer le moteur peut calculer le condensat et déclarer `accepted:true` (voir §4) | Testée |
| NC-03 / K-B | Incertitude du retard par vraisemblance de profil | F36b-1/2, F36c ; non-régression N36, N37 | 0 instable, inaptes ≤ borne | F36c : 0 instable ; Performance 8/7 251 (blanc) et 1/4 666 (AR(1)) inaptes (Ms 2,0–2,34), **tous P6/SNR 20** | `resultats-confirmation-F36b2-F36c.md`, `resultats-non-regression-N36.md`, `…-N37.md` | Performance sans marge (tableau §3) ; synthétique | Validée sur simulation |
| Réglage SIMC + Ms sur coins | `recommend.py` 1.4.0 | Campagnes F14, F22–F24, F35, F36 | Ms ≤ limite de l'objectif sur le modèle et sa boîte | F24 : 0 inapte sur robuste/équilibré/performance (2 709–2 733 chacun) ; F36c ci-dessus | `resultats-compromis-par-objectif-F24.md`, `resultats-coins-domaine-incertitude-F14.md` | Évaluation aux sommets de la boîte (pire cas non démontré sommet : écart observé ≤ 0,20 Ms) ; pas de garantie de stabilité universelle | Validée sur simulation |
| Intégrateurs / IPDT | Réglage PI, incertitude de structure | F16–F21, F25 | Inaptes ≤ 1 % | F19 non satisfait (1,97 %), F20 corrige la structure (0/2 737), F25 en bruit coloré 0/775 [0 ; 0,475 %] | `resultats-integrateurs-*-F19/F20/F25.md` | Synthétique ; essai court = intégrateur pur retenu par parcimonie (F18) | Validée sur simulation |
| Boucle fermée (2 étapes) | Identification en boucle fermée | F6, F7, S01 ensemble A | Règle G améliore la calibration | **Non adoptée** (F7 : G1 38,8 % < 90 %, G2 4,2 % > 1 %) ; S01 : 0 acceptation | `resultats-boucle-fermee-F6/F7.md`, `…-S01-ensemble-A.md` | Opération IPC `identify_closed_loop` marquée expérimentale, **sans chemin d'interface** | Implémentée, non validée (expérimentale) |
| Blocs constructeur | Conversion PI_B, PIDFF, PID_INT, PID_Compact (V2/V3) | Documentation officielle + tests de comportement | Équivalence documentée, valeurs « non qualifiées » | Conversion testée ; mention « non qualifiée » obligatoire (test `blocks.ps1`) | `engine/test_block_*`, `docs/validation/qualification-bloc-banc.md` | **Non testé chez le constructeur** (E0–E7 sur banc) | Testée |
| SCI-002/003 · 19 décembre 2026 | Comparaison PI Lambda et SIMC | Deux CSV puis deux modèles limites | Accord jusqu’à τ = 50 s pour λ = 12 s, θ = 0,5 s, puis distinction des commandes | τ = 4 s, IAE 12,5 bar·s et réponse en 34 s pour les deux méthodes. À τ = 100 s, écart de commande −2/75 % à 1 s | [Reproduction](revue-visuelle-candidate.md), `engine/test_pi_comparison_scenario.py` | Cas synthétiques, rendu Windows à contrôler | Validée sur simulation pour ces cas |
| Simulation nominale et défavorable | Simulation PI/PID, coins, actionneur | Tests moteur + captures | Cohérence graphiques ↔ paramètres | Vérifiée par captures lues (runs antérieurs) ; **captures du lot UI-1 à relire** | `tests/windows/screenshots.ps1`, artefact `ORIAS-captures` | Pas de poste Windows utilisateur | Testée |
| Obsolescence par dépendances, revue, journal d'audit | Chaîne de preuve scellée | 37 contrôles Orchestration + `blocks.ps1` | Journal chaîné intact ; libellés lisibles | Satisfait (CI) | `tests/Mkr.Orchestration.Tests`, `blocks.ps1` | Câblage de bout en bout partiel (statuts) | Testée |
| UI/UX (6 parcours) | Textes sans code technique, statuts, thèmes | `test_user_codes.py` (tout code moteur a un texte), `test_i18n.py`, captures | Aucun code brut | Tests verts ; **vérification visuelle du lot UI-1 en attente** | `tests/test_user_codes.py` | Jugement visuel humain nécessaire | Testée (visuel à confirmer) |
| Distribution Windows | Paquet portable + installateur MSI non signé | `verify.yml` (paquet extrait) + `installateur.yml` (install/mise à niveau/rétrogradation refusée/désinstallation) | Données utilisateur intactes, désinstallation propre | Réussi sur runner (run 48143106073) | `installateur-windows.md`, `tests/windows/installer.ps1` | **Non signé** ; runner administrateur ; poste vierge réel non testé | Testée (runner) |
| Journal des événements d'essai | Enregistrement et affichage en lecture seule | `acquisition.ps1`, Smoke, Orchestration | Faits tracés, libellés lisibles, chaîne intacte | Réussi (CI 0682def) | `statut-des-fonctions.md` | Types `step_detected`/`saturation_*` non produits ; historien non journalisé | Testée |
| Données réelles | Chaîne sur enregistrements TCLab publiés | F38 | Refus motivé si conditions non remplies | `fit_time` / `fit_step` (refus) | `resultats-donnees-reelles-F38.md` | Aucun cas d'acceptation réelle | Insuffisance de données |
| Physique (banc, installation) | Qualification sur procédé | Protocole P0–P4 | — | **Non réalisée** | `docs/validation/protocole-qualification-physique.md` | Jalon distinct obligatoire | Non réalisée |

## 2. Bilan des campagnes (objectifs, couverture, limites)
- **Couverture** : trois familles de procédés synthétiques principales (P2 FOPDT, P3 SOPDT, P6 à zéro non minimum de phase) × SNR {20, 50, 200} × durées {3, 5, 8 τ} ; bruit blanc et AR(1) 0,9 ; intégrateurs/IPDT (F16–F21, F25) ; non-linéarité (F4) ; boucle fermée (F6, F7). Environ 12 000 cas par campagne de confirmation (F36c) ; ≥ 7 000 recommandations par objectif.
- **Adoptées** : porte 1.3.0 + estimation automatique de la variation (F9b, F10b) ; K-B (F36c, N36, N37) ; structure IPDT (F20, F25).
- **Rejetées / non adoptées (publiées)** : règle G boucle fermée (F7) ; critère ARX automatique ; wrapper de recours (ADR 0011) ; F19 R1 et F18 R1 non satisfaits avant correction.
- **Ne pas répéter** : campagnes massives sans élément nouveau ; F37 est un pilote ciblé (≈ 600 cas).
- **Limites communes** : synthétique ; un seul générateur de bruit par famille ; aucune validation indépendante à l'aveugle réalisée (séparation d'accès non effective) ; aucune donnée d'installation industrielle.

## 3. Objectif Performance — décomposition des causes (mandat §3)
| Composante | Évidence | Traitement |
|---|---|---|
| Incertitude d'identification du retard (M-A) | sous-estimée par l'intervalle publié | **Corrigée par K-B** (profil de vraisemblance) |
| Incertitude structurelle (M-B, zéro RHP non modélisé) | tous les 9 inaptes de F36c sont P6/SNR 20 | **Non réductible** sans perte massive (K-C : ≈ 21 % d'abstentions) ; documentée |
| Queue d'estimation en AR(1) (M-C) | 1/4 666 | Documentée |
| Robustesse nominale / précision numérique / discrétisation | sommets de boîte + nominal, boucle échantillonnée (Euler avant/arrière) | Déjà dans le moteur (`recommend._sampled_worst`) |
| Contraintes d'actionneur | indépendantes de Ms | Traitées en simulation, non dans le critère |
| Domaine de qualification | Performance = Ms ≤ 2,0 **sur le modèle et sa boîte**, pas garanti sur le procédé réel | Rappelé dans le guide ; F37 étudie un indicateur d'alerte |

Références : Skogestad (2003, doi:10.1016/S0959-1524(02)00062-8) ; Grimholt & Skogestad (2018, J. Process Control 70, 36–46) ; Åström & Hägglund (2006). Aucun relèvement de la limite 2,0 ni cible nominale universelle n'est introduit ; l'objectif initial reste tracé (le journal enregistre l'objectif demandé).

## 4. Restrictions d'usage de la version candidate (liste exhaustive à ce jour)
1. Résultats **modèle, non qualifiés** : jamais « apte » sans validation humaine et protocole physique.
2. Familles prises en charge : FOPDT, SOPDT, intégrateur pur, IPDT ; **pas** d'ordre supérieur, non-linéaire, multivariable, ni stratégies avancées (cascade, feedforward, MPC…).
3. Études FOPDT/SOPDT enregistrées avant K-B ou sans incertitude du retard : consultables, **réglage refusé** jusqu'à ré-estimation.
4. Données : bruit blanc/AR(1) ≳ SNR 20 étudiés ; en deçà, abstention attendue ; la boucle fermée est expérimentale et sans interface.
5. Performance : marge nulle sur le Ms (≈ 0,1 % de dépassements synthétiques, 0 instable) ; zéro RHP indétectable à SNR 20.
6. Évaluation de la robustesse sur un **ensemble fini** (sommets de boîte + nominal) : ce n'est **pas** une garantie de stabilité robuste générale.
7. Blocs constructeur : valeurs « non qualifiées » tant qu'un rapport de banc signé ne couvre pas version logicielle, bibliothèque et micrologiciel.
8. Communication automate : **lecture seule** ; jamais d'écriture ; la saisie des paramètres dans l'automate est humaine.
9. Plateforme : Windows x64 ; paquet autonome sans installateur ni signature ; recette limitée (voir `recette-windows.md`).
10. Appels directs à l'IPC par un client tiers : le moteur est un processus enfant local (tubes stdin/stdout, aucun port réseau) et reste sans état ; il vérifie que la preuve `modelValidation` correspond au modèle réglé (`modelDigest`), mais ne peut pas authentifier l'appelant. Le modèle de menace retenu est donc : **seul le processus ORIAS lance le moteur** ; tout processus local pouvant lancer `mkr_engine.py` a déjà les droits de l'utilisateur et peut aussi modifier la base du projet. Une défense contre un processus local hostile relève du poste (droits, antivirus), pas d'ORIAS.
11. Journal d'événements d'essai (ADR 0014) : **enregistré** par l'acquisition directe de l'interface (début, perte/rétablissement de communication, changement de mode, interruption/fin ; une session par acquisition) et **affiché en lecture seule** (menu Projet → « Journal des événements d'essai… », libellés lisibles, identifiant technique en infobulle, vérification de la chaîne d'empreintes), distinct du journal d'audit. Vérifié par `tests/windows/acquisition.ps1` sur serveurs de référence. **Limites** : l'enregistrement continu « historien » n'alimente pas ce journal ; les événements `step_detected` et `saturation_*` ne sont pas produits par l'acquisition actuelle (types réservés) ; pas d'export du journal des essais ; aucune lecture sur automate réel.

## 5. Critères de sortie de la version candidate (mandat §9)
| Critère | État |
|---|---|
| Build Windows réussi | Succès : runs 47901971396 (ce577d7) et 48080121144 (7247546) |
| Tests scientifiques/fonctionnels dans le périmètre | Python 34 OK, Orchestration OK ; CI Windows en cours |
| Vérification visuelle réelle des six écrans | Captures du run ce577d7 lues (clair/sombre, 1024/1366/1920) : lot UI-1 confirmé ; relecture exhaustive des six écrans dans les deux thèmes à consigner |
| Aucune anomalie critique non maîtrisée | Aucune connue ouverte ; restrictions §4 |
| Paquet Windows installable | Distribution autonome (zip) ; **pas d'installateur signé** |
| Documentation utilisateur cohérente | Guide mis à jour (objectif de réglage) ; relecture finale à faire |
| Rapport de qualification scientifique | Ce document + résultats `docs/science/lot4/` |
| Liste exhaustive des restrictions | §4 |
| Protocole de qualification physique | Rédigé, **non exécuté** |
| Qualification industrielle complète | **Non revendiquée** |

## 6. Temps de calcul absolus (mandat §6) — mesure du 2026-12-08, conteneur Linux 4 cœurs, essai synthétique 2 × 160 points
| Opération | Médiane | Max (5 graines) |
|---|---|---|
| `fopdt.identify` (avec profil de retard, K-B) | 0,55 s | 1,76 s |
| `sopdt.identify` (avec profil de retard) | 0,78 s | 1,13 s |
| `recommend.calculate` (3 objectifs, FOPDT) | 0,29–0,35 s | — |

Le surcoût relatif de K-B (≈ ×2 sur l'identification) est **sans effet sensible pour l'utilisateur** (identification < 2 s, réglage < 0,4 s sur ces essais) : aucune optimisation n'est engagée (aucun changement de résultat à qualifier). Mesure indicative sur un poste ; les essais réels plus longs ou plus bruités n'ont pas été chronométrés.
