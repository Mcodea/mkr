# MKR — Guide de l'utilisateur : de l'essai au réglage

Ce guide suit la chaîne complète, avec les trois façons d'obtenir des données. Il dit aussi ce que MKR **ne fait pas**.
Tout réglage produit reste une **proposition technique** à valider en simulation, puis sur banc. MKR n'écrit jamais dans l'automate.

## 1. Choisir le mode de données

| Mode | Quand | Comment |
|---|---|---|
| **Importer des données déjà enregistrées** | Un historien ou un fichier existe | *Données CSV* → choisir le fichier. L'original et son empreinte sont conservés. Un historique long peut contenir plusieurs essais : voir §3. |
| **Acquisition en direct** | Vous faites l'essai maintenant, sur un banc autorisé | *Acquisition automate…* : Schneider (Modbus TCP) ou Siemens S7-1200/1500 (S7comm). Lecture seule, avec « Tester la lecture » avant l'essai. |
| **Fabriquer un historique** | Vous voulez enregistrer longtemps (heures ou jours) et chercher les essais après coup | *Acquisition automate…* → « Enregistrement continu ». Les segments sont enregistrés au fil de l'eau. |

Les trois modes aboutissent au même objet : des enregistrements horodatés MV/PV, avec leur provenance. Le moteur d'identification ne sait pas d'où ils viennent.

**Exports français.** Un fichier d'historien avec virgule décimale et date locale (`01/07/2026 08:00:00`) s'importe avec le point-virgule comme séparateur. MKR propose la décimale et la notation d'après le contenu : confirmez-les et choisissez le **fuseau** de l'enregistreur (par exemple `Europe/Paris`). Un enregistreur qui reste à l'heure d'hiver toute l'année se déclare en UTC avec ses décalages. Une heure qui n'existe pas ou qui est ambiguë lors d'un changement d'heure est refusée : le rapport de qualité la compte.

## 2. Faire un bon essai (ce que MKR exige, et pourquoi)

**Principe : un échelon de MV, régulateur en manuel, procédé stable.**

1. **Stabiliser** le procédé : PV constante (dans votre tolérance) pendant au moins quelques constantes de temps. MKR exige au moins 4 mesures stables avant l'échelon.
2. **Passer en manuel** et noter la MV. Un essai en boucle fermée n'est pas exploitable : le régulateur masque la dynamique du procédé. MKR **ne détecte pas** le mode de l'automate. C'est vous qui confirmez la case « boucle ouverte ».
3. **Amplitude** : assez grande pour dominer le bruit (MKR exige une réponse supérieure à 4 fois la tolérance PV), assez petite pour rester près du point de fonctionnement (5 à 10 % de l'étendue de MV en général). Évitez la saturation et, sur une vanne, la zone morte : un échelon plus petit que le jeu de la vanne n'agit pas.
4. **Durée** : au moins le retard plus 4 à 5 constantes de temps après l'échelon. Un essai trop court est signalé (`short_horizon`).
5. **Cadence** : au moins 20 mesures sur la montée, et une période inférieure au quart du retard si possible. Un échelon qui tombe entre deux mesures rend le retard incertain d'une période : MKR affiche l'intervalle.
6. **Deuxième essai, indépendant**, de préférence **dans l'autre sens** et d'amplitude comparable (rapport entre 0,5 et 2). Il sert de validation : MKR ne l'utilise jamais pour ajuster le modèle. Un essai aller-retour (montée puis descente) convient.
7. **Ne rien changer d'autre** : pas de perturbation de charge, pas de changement de consigne d'une boucle voisine.

## 3. Retrouver les essais dans un historique

Dans *Identification*, choisissez l'enregistrement et ses colonnes, renseignez les unités et les tolérances, puis « Rechercher les essais exploitables ».
- MKR liste les échelons que l'estimateur accepte, avec les lignes exactes du fichier d'origine. Il liste aussi ceux qu'il **écarte** et pourquoi.
- Il propose des paires, avec les sens opposés et les réponses stabilisées d'abord. Choisissez-en une : les deux plages sont renseignées pour l'estimation et la validation.
- Rien n'est lissé ni comblé : MKR ne fait que repérer des lignes.

## 4. Identifier et valider

1. **Critères** : cliquez « Proposer les critères ». Ils sont calculés à partir du bruit mesuré avant l'échelon, avant tout ajustement. Vous pouvez les durcir, pas les choisir après avoir vu le résultat.
2. **Comparer les modèles** : MKR examine les familles de modèles que l'orientation juge pertinentes (premier et deuxième ordre ; intégrateur pur ou avec inertie quand la réponse est une rampe), les compare sur l'essai de validation indépendant et garde la plus simple compatible, sauf si une famille d'ordre supérieur prédit nettement mieux. Chaque famille est annoncée « compatible », « incompatibilité démontrée » ou « données insuffisantes pour conclure » : ces trois états ne sont jamais confondus.
3. **Décision** : si le modèle est refusé, l'étude est conservée mais aucun réglage ne peut en être déduit. La raison est affichée (erreur de validation, corrélation des résidus, essai trop court, paramètre en borne).
4. **Lire le retard comme un intervalle** : θ est compris entre la valeur estimée et la valeur estimée augmentée de l'intervalle d'échantillonnage.
5. **Études anciennes** : une étude FOPDT ou SOPDT enregistrée avant l'estimation de l'incertitude du retard (ou dont cette incertitude n'a pas pu être estimée) reste consultable, mais MKR n'en déduit plus de réglage : refaites l'estimation à partir des essais. Le message indique la situation, sa conséquence (aucun réglage présenté comme robuste) et l'action à mener.

## 5. Régler et simuler

- **Réglages PI** (Lambda et SIMC) sur FOPDT, **PID SIMC** sur SOPDT. La cible rapide proposée (τc = retard) utilise la borne prudente du retard. Choisissez une cible plus lente si l'effort de commande ou la robustesse l'exige.
- **Lisez les marges** affichées avec chaque réglage : marge de phase, marge de gain, marge de retard et Ms. Les avertissements apparaissent en dessous de 30° de phase, de 2 de gain, ou au-dessus de 2 de Ms. Une cible plus rapide que le retard les dégrade vite. Ce sont des repères, pas des seuils d'acceptation.
- **Simulez avant tout** : saturation, vitesse de MV, perturbation, bruit de mesure, passage manuel → automatique, sensibilité aux erreurs de modèle (±gain, ±τ, ±θ).
- Un meilleur indicateur en simulation n'est **pas** une garantie de stabilité ni de compatibilité avec le bloc de l'automate.

## 6. Passer au bloc de l'automate

MKR calcule des coefficients **génériques** (forme idéale, e = SP − PV, unités physiques). Les blocs Schneider (PIDFF, PID_INT) et Siemens (PID_Compact) n'ont pas tous la même structure, ni les mêmes unités ni la même normalisation.
- **État actuel : aucune conversion n'est qualifiée.** MKR n'exporte aucun paramètre « prêt à charger ». Pour le **PIDFF** de Schneider (structure mixte), le bouton « Valeurs du bloc PIDFF… » de l'écran de réglage affiche les valeurs que la documentation officielle autorise : kp, ti, td, kd, `rev_dir`, valeurs neutres à régler et points à déterminer sur l'installation. Elles sont **documentaires et non qualifiées** : à relire, à saisir à la main, puis à essayer avec le protocole de banc. La structure parallèle n'est pas convertie, car la documentation y est incohérente. Le bouton « Blocs PID_INT et PID_Compact… » fait de même pour le PID_INT de Schneider (PI seulement : sa dérivée n'a pas d'équation dans le manuel) et pour le PID_Compact de Siemens V2.0 à V2.4 et V3.0. Il demande les valeurs de l'installation (étendues de la mesure et de la sortie, période TS ; version, pourcentage de sortie par unité de MV, CPU et micrologiciel facultatifs) et n'en suppose aucune. Une version de PID_Compact absente du tableau du manuel pour la CPU indiquée est refusée. L'écran de la fiche de bloc et le PDF le disent.
- Pour chaque bloc, il faut d'abord relever dans la documentation officielle l'équation, la forme, les unités et la normalisation de la version utilisée, puis la qualifier sur banc avec le protocole `docs/validation/qualification-bloc-banc.md`.
- **Signe du gain :** MKR donne un Kp signé (négatif si le gain du procédé l'est). Le PIDFF refuse un Kp négatif (statut 080, pas de sortie) et PID_Compact n'accepte pas un gain négatif : il faut |Kp| et l'inversion du sens d'action (`rev_dir`, « Invert control logic »). Sources et niveau de preuve : catalogue des blocs.
- **Unités du temps :** PID_Compact attend Ti et Td en secondes. Pour un bloc dont le temps est un entier converti en durée IEC, vérifiez l'unité de cet entier.
- Tant que ce n'est pas fait, la saisie dans le bloc est manuelle, sous votre responsabilité, avec des essais en manuel puis en automatique à faible amplitude.

## 7. Ce que MKR ne fait pas (aujourd'hui)

- **Identification en boucle fermée** et à partir de données d'exploitation « sales » : un régulateur actif masque le procédé.
- **Lecture du mode** (manuel ou automatique) et de la consigne de l'automate pour contrôler qu'un essai est bien en boucle ouverte.
- **Procédés intégrateurs** avec un régulateur : l'identification intégrateur existe, mais le réglage PI/PID n'est calculé que pour le premier et le second ordre.
- **Garantie de stabilité sur le procédé réel** : MKR calcule les marges de gain, de phase, de retard et le pic de sensibilité Ms du modèle **nominal**, avec leurs avertissements, et fait varier gain, τ et θ dans l'analyse de sensibilité. Ni l'un ni l'autre ne garantit la stabilité du procédé réel.
- **Conversion qualifiée** vers PIDFF, PID_INT et PID_Compact.

## Procédés intégrateurs (cuve, position)

Pour un modèle **intégrateur** accepté à la validation, MKR calcule un PI par la règle SIMC des procédés intégrateurs (Skogestad, *Journal of Process Control* 13, 2003) : Kc = 1 / (k′ (τc + θ)), Ti = 4 (τc + θ), où k′ est la pente (unité PV par seconde et par unité MV), θ le retard et τc la durée de réponse choisie. Le signe de Kp est celui de la pente. Les marges de gain et de phase et la sensibilité maximale de la **boucle nominale** sont affichées ; une réponse plus rapide que le retard (τc < θ) est signalée (`tight_response`) car le dépassement croît nettement (vérifié en simulation : environ 28 % à τc = θ, 69 % à τc = θ/5). **Structure non exclue (étude F20).** Sur un essai court, un intégrateur pur n'est pas distinguable d'un intégrateur avec constante de temps dont la rampe n'est pas encore atteinte ; la boîte d'incertitude des paramètres ne mesure pas cette erreur de structure (1,3 % de réglages inaptes sur données synthétiques, essais de 2 à 8 constantes de temps). MKR juge donc le réglage de l'intégrateur sur **l'ensemble des modèles compatibles avec l'essai** (région de profil à 99 % de l'intégrateur avec inertie) : 0 réglage inapte sur 2 737 (borne supérieure 0,14 %), au prix d'une boucle **environ 2,4 fois plus lente** en médiane ; un essai plus long ou moins bruité réduit cet écart. Le PI/PID optimisé n'est alors pas proposé (son optimisation ne couvre que la boîte de paramètres). Une étude enregistrée avant cette version n'a pas cet ensemble : son réglage reste affiché mais comme **indicatif** ; relancer l'identification. **Confirmation et coût mesurés (F21, F22, F24).** Sur 3 200 essais neufs, la chaîne réelle de l'application donne 0 réglage inapte sur 2 726 (borne supérieure 0,14 %). Le prix : IAE d'un échelon de consigne ×1,66 en médiane (jusqu'à ×4) par rapport à un réglage sans jugement de l'ensemble de modèles ; **choisir un objectif moins exigeant le réduit** : « performance » donne un IAE ×0,84 de celui de « équilibré », « équilibré » ×0,69 de celui de « robuste » (médianes ; ordre respecté dans 100 % des 2 345 cas appariés), sans réglage inapte observé pour aucun des trois objectifs (0 sur 2 709 à 2 733 recommandations par objectif, borne ≤ 0,14 %). Résultats synthétiques sur échelon de consigne (ni perturbation de charge ni effort de commande), non qualifiés industriellement. Résultat synthétique, non qualifié industriellement. Les valeurs du bloc PIDFF s'obtiennent ensuite avec le même bouton que pour les autres modèles ; elles restent documentaires et non qualifiées. L'écran dédié n'existe pas encore : le calcul est disponible dans le moteur et l'atelier de validation.


## Le modèle est-il toujours valable ? (suivi après mise en service)

Le moteur sait confronter un modèle FOPDT, SOPDT ou intégrateur validé à un **nouvel échelon** en boucle ouverte (même lecture que l'identification). Il prédit le nouvel essai avec l'ancien modèle, applique la même règle d'acceptation que la validation (erreur de prédiction contre le bruit mesuré, corrélation des résidus), puis réestime l'essai seul. Un paramètre n'est signalé que s'il change **de façon significative** (plus de trois erreurs-types) **et** au-delà d'un seuil relatif (gain 10 %, constante de temps 15 %, retard 25 %). Verdicts : `consistent`, `drift` (le modèle échoue et un ou plusieurs paramètres ont bougé, désignés), `parameter_changed_prediction_acceptable`, `inconsistent_without_parameter_change` (le modèle ne prédit plus dans le bruit sans qu'un paramètre seul explique l'écart : structure ou perturbation). Un bruit seul ne déclenche pas d'alarme (au plus 1 sur 20 réalisations simulées). Ce contrôle ne dit rien du régulateur et n'est validé que sur des simulations. Dans l'écran d'identification, un modèle FOPDT, SOPDT ou intégrateur **accepté** affiche le bouton « Vérifier le modèle sur un nouvel essai… » : choisissez le nouvel échelon dans la zone Validation (autre enregistrement, ou plage disjointe de celles qui ont servi au modèle ; sinon refus), les unités et les tolérances. Les critères d'acceptation sont ceux enregistrés avec le modèle. Le modèle enregistré n'est jamais modifié.

Les erreurs-types des trois familles viennent de la matrice jacobienne numérique du modèle au point estimé (variance résiduelle divisée par n − p), **augmentée de l'incertitude du plateau initial** : la ligne de base est elle-même une moyenne d'échantillons bruités, et l'ignorer sous-estimait l'erreur du gain d'un facteur 2 (rapport publiée/réelle de 0,44 à 0,47 pour le SOPDT et le FOPDT). Calibrage par Monte Carlo (25 tirages, bruit 0,03) : rapport entre 0,9 et 1,4 pour le FOPDT et le SOPDT, entre 1,06 et 1,5 pour l'intégrateur, donc légèrement prudent. Aucune valeur n'est publiée si le problème est mal conditionné. Le seuil relatif reste la condition principale ; le modèle de Broïda n'est pas couvert.

## Domaine de validité mesuré (simulation, bruit blanc ; non qualifié industriellement)
Mesuré le 2026-12-01 sur 4 320 essais synthétiques (`docs/science/lot4/resultats-bruit-colore-W9b.md`, chaîne par défaut : orientation en aide, porte de validation, comparaison, réglage guidé) — **proportion d'essais pour lesquels ORIAS propose un réglage** (aucun réglage inapte n'a été observé en bruit blanc : 0 sur 1 088 recommandations) :
| Procédé | Essai de 5 constantes de temps (SNR 50 / 200) | Essai de 8 constantes de temps (SNR 50 / 200) |
|---|---|---|
| Intégrateur (pur ou avec inertie) | 98 % / 96 % | 97 % / 99 % |
| Autorégulant, premier ordre exact | 100 % / 99 % (essai de 5 constantes ; 8 constantes : mêmes ordres de grandeur) | |
| Autorégulant, deuxième ordre | 84 % / 52 % | |
| Autorégulant, ordre 3–4 (retards en série) | 89 % / 12 % | |
| Autorégulant, réponse inverse | 67 % / 14 % | |
Lecture : (i) **un essai plus long que 5 constantes de temps n'apporte presque rien** ; (ii) **un bruit plus faible ne garantit pas plus de réglages** pour les procédés autorégulants : à SNR 200 la porte voit l'erreur de structure d'un modèle du premier ou du deuxième ordre sur un procédé d'ordre supérieur (ordre 3–4 : 12 % de réglages ; réponse inverse : 14 %) et **refuse**, alors qu'un procédé du premier ordre exact reste traité à 99 % ; le refus est honnête (le modèle ne représente pas le procédé), depuis l'étude F9b, MKR **estime automatiquement** la variation du procédé à partir de l'erreur sur l'essai de validation et de l'écart entre les deux essais indépendants, et le réglage guidé l'utilise si un réglage robuste existe (étude « apte à la régulation », distincte de la qualité d'identification) ; la saisie manuelle de la variation reste facultative, réservée à un expert disposant d'une information physique justifiée, et ne peut jamais abaisser la variation estimée ni contourner les critères de sécurité (`resultats-aptitude-estimee-F9b.md`) ; si la variation ne peut pas être estimée (essais insuffisants, gain de signe opposé entre les deux essais…), le réglage est affiché « INDICATIF — robustesse NON établie » (jamais « recommandé ») et le gain de signe opposé interdit tout réglage ; (iii) en dessous de SNR 50 la proportion diminue (voir les résultats par SNR) ; (iv) ces chiffres décrivent des simulations : **ils ne valent ni garantie ni qualification pour votre procédé**.

## Objectif de réglage (Robuste / Équilibré / Performance) : ce qu'il règle et ce qu'il ne garantit pas
L'objectif est une **préférence**, jamais un substitut aux contrôles de stabilité : un réglage n'est proposé que si la boucle est stable sur le modèle nominal **et** sur les extrémités de la zone d'incertitude du modèle, quel que soit l'objectif. L'objectif fixe seulement la limite de sensibilité maximale (Ms) acceptée sur cette zone : 1,4 (Robuste), 1,7 (Équilibré), 2,0 (Performance).
- La zone d'incertitude vient de l'identification (erreurs-types et, pour FOPDT/SOPDT, intervalle de vraisemblance de profil du retard). Elle couvre l'incertitude **estimée**, pas une erreur de structure du modèle ni une variation du procédé hors des essais.
- **Mesuré en simulation (bruit blanc et AR(1), non qualifié industriellement)** : aucun réglage instable parmi les réglages proposés dans les campagnes F36c/N36/N37. L'objectif **Performance n'a aucune marge** : la limite 2,0 est aussi le seuil d'inaptitude retenu pour juger les réglages, de sorte que ≈ 0,1 % des réglages Performance (8 sur 7 251 en bruit blanc, 1 sur 4 666 en AR(1)) dépassent légèrement 2,0 sur le procédé réel (max. observé 2,18 sur les cas instruits), sans instabilité. Si votre procédé n'admet pas ce dépassement, choisissez Équilibré ou Robuste.
- Si les données ne permettent pas d'estimer l'incertitude (par ex. retard non estimable), MKR **refuse de qualifier le réglage de robuste** (raison `delay_uncertainty_unavailable`) au lieu de le proposer.
- Ces mesures portent sur des procédés simulés : une mise en service doit être validée par un essai sur l'installation (échelon en boucle fermée, marge de sécurité de l'actionneur).
