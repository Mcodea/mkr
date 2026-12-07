# Protocole de qualification physique d'ORIAS (jalon obligatoire distinct)

**Statut : protocole préparé — AUCUN essai physique n'a été réalisé.** Ce document ne qualifie rien. Il décrit ce qu'un exploitant, accompagné d'un ingénieur de régulation, doit exécuter **avant** de déclarer ORIAS qualifié pour un périmètre écrit. Il complète `kit-qualification.md` (essais A1–A5, I1–I4, R1–R2, J1–J3 sur banc) et `qualification-bloc-banc.md` (E0–E7 des blocs constructeur), sans les remplacer ; il y ajoute la progression banc → installation industrielle, les prérequis, les limites d'exploitation, les critères d'arrêt et le retour à l'état initial.

## 0. Principes non négociables
1. **Lecture seule côté automate.** ORIAS lit (Modbus fonctions 03/04, S7 lecture) et n'écrit jamais dans un automate ni un régulateur. Les paramètres calculés sont **saisis par un opérateur habilité** dans l'outil du constructeur. Essai A2 (capture réseau sans trame d'écriture) **préalable à tout autre**.
2. **Critères fixés avant les mesures** (feuille signée), jamais modifiés après lecture des résultats ; un essai échoué est consigné, pas répété jusqu'à réussite sans trace.
3. **Un historique réel ne prouve pas le comportement d'un nouveau PID** : seuls l'identification et la validation hors échantillon (I1–I3) se jugent sur des essais en boucle ouverte ; le comportement du PID calculé se juge sur un **essai en boucle fermée** (R1–R2) réalisé sous autorisation.
4. **Décision de qualification = humaine** (exploitant, périmètre écrit, version exacte du logiciel, des bibliothèques et du micrologiciel). ORIAS n'émet aucun pourcentage de fiabilité.

## 1. Progression (chaque étape conditionne la suivante)
| Étape | Support | Objet | Passage à l'étape suivante |
|---|---|---|---|
| P0 | Poste seul | Installation du paquet autonome, empreintes, journal d'audit | Recette Windows signée |
| P1 | Banc de simulation (procédé simulé dans l'automate, K, τ, θ connus) | A1–A5, E0–E7 des blocs, I1–I3 sur modèle connu | Tous critères de la feuille satisfaits |
| P2 | Banc physique à faible enjeu (ex. eau, température ambiante, petite cuve, ventilateur/chauffage de laboratoire) | I1–I4, R1–R2 en boucle fermée réelle | Écarts ≤ tolérances de la feuille, aucun arrêt d'urgence |
| P3 | Installation industrielle, boucle non critique, hors production si possible | Mêmes essais, plage réduite | Revue sécurité + accord de l'exploitant |
| P4 | Installation industrielle, périmètre cible | Suivi en exploitation (dérive du modèle), revue périodique | — |

## 2. Prérequis et autorisations (à remplir **avant** P2/P3)
- Boucle désignée (tag, procédé, actionneur, capteur) ; schéma TI/P&ID ; dossier de sécurité de la boucle ; analyse des conséquences d'un écart (qualité, personnes, environnement, matériel).
- Autorisation écrite du responsable d'exploitation et du responsable sécurité ; procédure de consignation/dérogation ; opérateur habilité présent en permanence ; moyen d'arrêt d'urgence indépendant d'ORIAS.
- Sauvegarde des paramètres initiaux du régulateur (copie, empreinte, photo de l'écran) **avant** tout essai ; définition de la **valeur de repli** (sortie manuelle sûre).
- Version d'ORIAS (build, empreinte du paquet), moteur, bibliothèque de blocs, micrologiciel de l'automate, période d'exécution du bloc.
- Adresse du bit mode manuel/auto déclarée par l'utilisateur (lecture) ; synchronisation d'horloge capteur/automate/poste documentée.

## 3. Limites d'exploitation (à fixer par grandeur, valeurs numériques écrites par l'exploitant)
| Grandeur | Points propres à la grandeur à fixer à l'avance |
|---|---|
| Débit | Plage d'ouverture de vanne admissible, pente maximale de MV (coup de bélier), temps de réponse attendu (court : période d'échantillonnage ≤ θ/5), bruit de mesure (turbulence), saturation de vanne |
| Pression | Pression maximale admissible de service et soupapes, vitesse maximale de montée, comportement gaz (rapide) vs liquide ; risque de dépassement : amplitude d'échelon réduite |
| Niveau | Procédé **intégrateur** (IPDT) : limites haute/haute-haute et basse/basse-basse, volume tampon, durée maximale d'un échelon avant débordement ; essais en boucle ouverte bornés par le temps de remplissage |
| Température | Constantes de temps longues : durée d'essai de plusieurs τ, dérive ambiante, asymétrie chauffage/refroidissement, limites de température de produit/matériel |

Pour toute grandeur : amplitude d'échelon minimale pour un rapport signal/bruit suffisant (la porte d'ORIAS refuse sinon) et maximale pour rester dans le domaine linéaire et les limites ci-dessus ; **au moins deux échelons indépendants de sens opposés**, un troisième réservé à la prédiction (I2).

## 4. Acquisitions et essais
1. A1–A5 (lecture, non-écriture, cadence, coupure, mode) — kit §1.
2. Identification en boucle ouverte : deux échelons (entraînement/validation), un troisième (qualification) ; ORIAS accepte, refuse ou s'abstient ; **le refus est un résultat** (I1, I4).
3. Réglage guidé : objectif Robuste d'abord ; Équilibré et Performance seulement après P2 réussi pour l'objectif précédent ; saisie manuelle des paramètres par l'opérateur habilité ; mode, unités et forme du bloc vérifiés (E0–E7).
4. Essai en boucle fermée (R1–R2) : échelon de consigne **réduit**, réponse mesurée comparée à la simulation d'ORIAS dans la tolérance fixée ; marge de gain mesurée (méthode d'oscillation entretenue uniquement sur banc P2, **jamais** en P3/P4).
5. Suivi (P4) : détection de dérive du modèle validé ; toute dérive déclarée rouvre la validation.

## 5. Critères d'acceptation (modèle, à figer par l'exploitant avant l'essai ; les valeurs de `kit-qualification.md` sont le plancher)
- I1 : décision d'ORIAS conforme à celle d'un ingénieur en aveugle ; refus avec motif lisible.
- I2 : erreur RMS de prédiction du 3ᵉ échelon ≤ 2 × bruit mesuré.
- I3 : répétabilité gain ≤ 15 %, τ ≤ 25 %.
- R1 : dépassement et temps d'établissement dans ± 30 % de la simulation ; R2 : marge de gain mesurée ≥ moitié de la calculée.
- **Aucune instabilité** observée ; Ms réel (estimé sur la réponse mesurée) ≤ limite de l'objectif choisi, ou écart expliqué et consigné.
- A2 : zéro trame d'écriture.

## 6. Conditions d'arrêt immédiat
Franchissement d'une limite de la feuille (§3) ; oscillation croissante ou non amortie ; sortie saturée sans reprise ; perte de communication (`connection_lost`) ; demande de l'opérateur ou du responsable sécurité ; alarme process. Action : l'opérateur habilité passe en **manuel** à la valeur de repli ; ORIAS ne commande rien.

## 7. Retour à l'état initial
Restaurer les paramètres sauvegardés (§2), vérifier relecture identique (empreinte), mode automatique d'origine, consigne d'origine ; consigner heure, opérateur, écarts ; exporter le journal d'audit et noter l'empreinte de tête hors du poste.

## 8. Rapport et décision
Rapport selon le gabarit du kit §6, plus : feuille de critères signée avant essais, courbes brutes (empreintes SHA-256), écarts de procédure, restrictions retenues. Décision : *non qualifié* / *qualifié pour le périmètre* (familles de modèles, grandeur, plage de gain, retard/τ, bruit, objectifs autorisés). Cette décision, la signature et la date sont **humaines** ; sans elles, les résultats d'ORIAS restent « modèle, non qualifié ».

## 9. Ce que ce protocole n'établit pas
Il ne remplace ni l'analyse de risques de l'installation, ni la validation des blocs constructeur (E0–E7), ni les exigences réglementaires du site (sécurité fonctionnelle, cybersécurité IEC 62443, ATEX, etc.), qui relèvent de l'exploitant.
