# Protocole F38 — chaîne d'identification sur les enregistrements TCLab publiés (recherche de jeux réels, mandat du 2026-12-08)

**Pré-enregistré avant tout calcul sur ces fichiers (2026-12-08).** Descriptif : aucun critère d'adoption, aucun paramètre ajusté, aucune donnée ajoutée ni retouchée.

## Sources (inspectées, non versionnées)
- `jckantor/CBE32338` (MIT pour le code ; texte CC BY-NC-ND 4.0 : **licence des données non établie, aucune redistribution**), `ndcbe/controls` : notebooks et fichiers `step-test-data.csv` (SHA-256 `902095dd…b56b9`, identique à `Step_Test_Data.csv` de `ndcbe/controls/tclab`) et `tclab-data.csv` (SHA-256 `fcbca9d3…cd20a`). Procédé : Temperature Control Lab (Arduino, chauffage 1 / capteur 1), **mesures réelles**, période 1 s, 800 s, T ambiante documentée par les auteurs (21 °C pour step-test, valeur initiale 23,8 °C pour tclab-data), chauffe 1 à 50 % (P1 = 4,0 W).
- Dépôts universitaires/publications : `ndcbe/controls` contient aussi des enregistrements de **boucle fermée** (`data_2020*.csv`, colonnes Time, T1, T2, U1, U2, SP1, SP2, pas ≈ 5 s, ≈ 100 lignes) : réservés à la voie expérimentale de boucle fermée, non évalués ici.
- APMonitor (TCLabRegression) ne publie **pas** de fichier : le code génère les données avec un matériel ; rien à télécharger.

## Question et mode opératoire
Les deux enregistrements en boucle ouverte satisfont-ils les exigences de la chaîne (échelon d'entrée observé, plateau initial, deux essais indépendants) ? Pour chacun : `fopdt.read_step` (tolérances 0,01 sur l'entrée, 0,05 °C sur la sortie, résolution déclarée du capteur), puis, si accepté, `find_steps` et identification ; les secondes écoulées sont placées sur une origine UTC arbitraire **pour la lecture uniquement** (transformation documentée, valeurs inchangées). Les lignes à horodatage dupliqué sont lues telles que publiées : si la chaîne les refuse, c'est le résultat.

## Lecture (figée)
- Un refus motivé (`fit_step`, plateau insuffisant, horodatage dupliqué) est un résultat, **pas** un échec, et n'autorise ni l'ajout d'un plateau artificiel ni l'édition du fichier.
- Un seul essai exploitable ne permet pas la validation indépendante exigée : aucun modèle n'est alors « accepté » ; le fait est consigné.
- Si aucun jeu ne satisfait la chaîne, la limite « cas d'acceptation réelle manquant » reste **ouverte pour la qualification physique**.
