# Identification en boucle fermée (`closed_loop.py` 0.1.0) sur S01, ensemble A — résultats

Pré-enregistrement : `protocole-evaluation-boucle-fermee-S01.md` (commit antérieur à l'exécution). Script : `tests/reference/real_data/closed_loop_s01.py` ; données : `resultats-boucle-fermee-S01-ensemble-A.json` ; archive S01 v2.0 (SHA-256 `e31b41da…128e`). **6 fichiers de l'ensemble A × 5 segments de 6 000 lignes × 2 modes de temps = 60 évaluations**, données réelles en boucle fermée (régulateur PID adaptatif), un seul banc, développement seulement.

## Résultats
| Mode de temps | Cas | Décision |
|---|---|---|
| Horodatages **natifs** du fichier | 30 | **30 refusés** `cl_time` (horodatages en double ou non strictement croissants, constat F-S01-2) |
| `Time_s` converti en horodatages | 30 | **24 refusés** `cl_saturation` (commande à une limite 0 ou 100 % dans la fenêtre) ; **6 identifiés mais non acceptés** par la porte |

Les 6 cas non acceptés (Baseline_80, Disturbance_LowOutflow_50) : erreur de validation 0,53 à 5,35 contre une limite de 0,33 à 0,36 ; autocorrélation des résidus 0,89 à 1,00 ; dispersion de gain et de constante de temps excessive ; **gains estimés incohérents entre segments** (K = 6,1 ; −4,5 ; 1,6 ; 7,2 ; −7,7 ; 6,6 ; τ de 8 à 100 s). Raisons rapportées : `validation_rmse`, `dispersion_gain`, `dispersion_tau`.

## Constats
1. **Aucune acceptation, donc aucun faux acceptation** : sur ces données le moteur refuse tout, pour des raisons qu'il énonce. Ce n'est pas démontré utile : 0 modèle exploitable sur 60 évaluations.
2. **F-CL-1 — politique de temps.** Avec les horodatages natifs (résolution d'une seconde, gigue d'acquisition, doublons), **la voie en boucle fermée refuse tout** (`cl_time`). Une colonne de temps écoulé numérique (`Time_s`) existe dans le fichier mais le moteur n'accepte que des horodatages : une exploitation réelle d'un export de ce type exige aujourd'hui une conversion manuelle. **Développement à étudier** : accepter une colonne de temps numérique (secondes) comme base de temps, ou une politique documentée de dédoublonnage — avec pré-enregistrement.
3. **Les hypothèses de la méthode ne tiennent pas sur ce banc** : régulateur adaptatif à gains variables (système variant dans le temps) et procédé de niveau dont le comportement n'est pas un premier ordre pur ; l'estimation instable entre segments en est la signature. Résultat attendu pour une méthode « validée sur simulation seulement ».
4. **Saturation** : 24 refus sur 30 : le refus à la limite d'actionneur est correct (les fenêtres saturées n'excitent pas le procédé) ; il illustre l'utilité des limites déclarées (`mvLower`, `mvUpper`).
5. **Limites** : ensemble de développement ; un banc ; pertes de capteur (niveau = 0) non retirées ; découpage fixe ; aucune conclusion de validité, d'aptitude à la régulation ou de généralisation.

## Décision
La voie reste **expérimentale, niveau 3 (simulation) + comportement de refus observé sur un banc réel**. Aucune modification du moteur. Travaux justifiés : F-CL-1 (base de temps numérique) ; évaluer la voie sur un jeu réel en boucle fermée **à régulateur fixe** (aucun n'a été trouvé dans les sources publiques inspectées : voir l'addendum A4 de `donnees-reelles-preparation.md`) ; avec le diagnostic, exclure les échantillons de pertes de capteur avant identification.
