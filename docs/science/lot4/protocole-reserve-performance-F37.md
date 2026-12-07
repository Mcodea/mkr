# Protocole F37 — la « réserve » de l'objectif Performance prédit-elle les dépassements de Ms ? (pilote diagnostique, pré-enregistré)

**Pré-enregistré avant tout code et toute exécution (2026-12-07).** Suite du mandat de finalisation (§3 : « causes racines des dépassements résiduels de Performance, sans relever Ms = 2 ni inventer de cible nominale universelle »), de `instruction-inaptes-F35-F36a.md` (mécanismes M-A/M-B/M-C) et de `resultats-confirmation-F36b2-F36c.md`.

## Constats préalables (lus dans les données publiées, avant ce protocole)
- Chaîne de production = bras B de F36c (K-B intégré). Recommandations Performance : 7 251 (blanc, F36ca) et 4 666 (AR(1) 0,9, F36cb) ; **inaptes (Ms vrai > 2,0) : 8 et 1, 0 instable**. Les 9 sont **toutes P6, SNR 20** (famille à zéro à partie réelle positive, M-B : erreur structurelle indétectable à ce bruit) ; Ms vrai de 2,00 à 2,08 (blanc) et 2,34 (AR(1)).
- Le réglage Performance est, **par construction**, le plus rapide dont le Ms pire cas (sommets de la boîte + nominal) ≤ 2,0 : sa « réserve » `2,0 − worstPeakSensitivity` est donc ≈ 0 pour tous ; elle ne peut discriminer que par l'écart de la grille de recherche. Le seul indicateur disponible à la décision qui puisse porter une information est l'**écart d'incertitude** `worstPeakSensitivity − Ms nominal` (sensibilité du réglage à la boîte) et la **réserve** elle-même. Les quatre autres grandeurs (SNR estimé, ratio retard/τ, etc.) ne sont **pas** explorées : 9 positifs ne permettent pas de sélectionner parmi de nombreux candidats sans surapprentissage.

## Question
Existe-t-il, parmi les deux indicateurs ci-dessus (calculés par le moteur courant, déjà publiés dans `recommendation`), une règle d'avertissement « Performance sans marge fiable » qui sépare les inaptes des autres recommandations Performance, avec un taux d'alerte tolérable ?

## Données et calcul
Pilote `run_f37.py` : recalcul **exact** (mêmes bancs F36c, mêmes graines, mêmes clés) de la chaîne de production pour (a) les **9 clés inaptes** ; (b) un échantillon **aléatoire** (`random.Random(38)`) de **300 clés** parmi les recommandations Performance de F36ca de la strate P6/SNR 20 **non inaptes**, et **300** parmi F36cb de la même strate. Le recalcul doit retrouver les `ms`/`inept` publiés (contrôle d'identité, discret exact, flottants 1e-6) ; sinon le pilote est invalide. Sorties : `worstPeakSensitivity`, Ms nominal, réserve, écart d'incertitude, `ms` vrai.

## Règle de décision (figée)
- **Développement** = F36ca (blanc) : on prend, pour chaque indicateur, le seuil `t` = valeur qui **signale les 8 inaptes** (borne la plus défavorable parmi eux). **Taux d'alerte** = part des 300 non inaptes signalés.
- **Validation** = F36cb (AR(1)) sans réajuster `t` : l'inapte (1 cas) doit être signalé.
- **Adoption d'un avertissement** : taux d'alerte (développement) ≤ 30 % **et** inapte de validation signalé **et** taux d'alerte de validation ≤ 30 %. Sinon : **aucun indicateur n'est adopté** ; le résultat est publié tel quel (inaptes non prédictibles par ces grandeurs).
- Dans tous les cas : aucun seuil de Ms, aucun objectif, aucune politique modifiés ; Robuste/Équilibré intacts.

## Limites
Strate unique (P6/SNR 20) car tous les positifs y sont ; 9 positifs au total (Clopper–Pearson sur la sensibilité : 8/8 ⇒ borne inf. 63 %) ; synthétique ; l'absence d'alerte ne garantit rien ; une alerte éventuelle est une **aide à la décision**, pas une qualification. Ni boucle fermée, ni données physiques.

## Conséquence documentaire (indépendante du résultat)
Le guide et le rapport de qualification déclarent : Performance = Ms ≤ 2,0 **garanti sur le modèle et sa boîte**, Ms réel observé > 2,0 sur ≤ 0,11 % (blanc) / 0,02 % (AR(1)) des recommandations synthétiques, tous P6 SNR 20, 0 instable ; l'écart est d'origine **structurelle** (zéro non modélisé), non réductible par un relèvement de marge sans perte massive de réglages sûrs (K-C : ≈ 21 % d'abstentions).
