# Résultats F38 — enregistrements TCLab publiés (protocole : `protocole-donnees-reelles-F38.md`)

Banc : `tests/reference/real_data/evaluate_tclab_f38.py` (lecture seule, aucune retouche). Aucune donnée brute versionnée (licence non établie).

| Fichier (SHA-256) | Lignes | Résultat de la chaîne | Constat |
|---|---|---|---|
| `step-test-data.csv` (`902095dd…b56b9`) | 801 | **Refus `fit_time`** (tolérances 0,05 et 0,01) | Les deux premières lignes portent le **même horodatage 0,0** (Q1 = 0 puis 50) : un seul échantillon de ligne de base, puis l'échelon. Aucun plateau initial enregistré ; l'état stationnaire initial n'est affirmé qu'en prose. Un seul essai (0 → 50 %), pas de sens opposé ni d'essai de validation. |
| `tclab-data.csv` (`fcbca9d3…cd20a`) | 800 | **Refus `fit_step`** | Entrée constante (Q1 = 50 %) : aucun échelon observé. |

## Lecture
- Données **réellement expérimentales** (Arduino TCLab, période 1 s) mais **non conformes aux exigences de la chaîne** : refus justifiés, conformes à la règle « ne pas fabriquer de plateau ni dédoubler un horodatage ». Aucune modification du fichier ni des seuils.
- Ce n'est **ni** une incompatibilité démontrée du procédé TCLab (un essai conforme — plateau, deux échelons — l'identifierait probablement), **ni** une preuve d'acceptation : insuffisance de données.
- Boucle fermée Notre Dame (`data_2020*.csv`, ≈ 100 lignes à ≈ 5 s) : non évaluée, voie expérimentale seulement.
- Recherche : Zenodo (API), dépôts GitHub universitaires (Kantor, Notre Dame), APMonitor (code générateur, pas de fichier). 4TU : serveur renvoyant 502 ; Mendeley accessible mais sans jeu à échelons isolés identifié ; IEEE DataPort exige un compte (non consulté). github.io non joignable (proxy) : notebooks lus via les dépôts.
- **Limite conservée ouverte** : cas d'acceptation réelle de la chaîne FOPDT/SOPDT à produire par la qualification physique.
