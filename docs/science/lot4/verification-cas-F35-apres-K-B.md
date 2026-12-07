# Vérification de K-B sur les 18 cas inaptes de F35 (étape 7 du mandat)

Moteur intégré (fopdt 1.5.0 / sopdt 1.2.0 / recommend 1.4.0 / fitness 1.3.0), exécuteurs `run_f35a.py` / `run_f35b.py` avec `--keys` (mêmes graines, mêmes cas que F35), exécution locale ; chiffres : `verification-cas-F35-apres-K-B.json`. **Ce ne sont pas des données indépendantes** : ces 18 cas ont été choisis parce qu'ils étaient inaptes (biais de sélection) ; la confirmation indépendante est F36c (indices 100000/101000) et N36.

Ms vrai du réglage recommandé, après correction (avant : voir `instruction-inaptes-F35-F36a.md`) :
| Cas | Procédé | Modèle | Robuste | Équilibré | Performance |
|---|---|---|---|---|---|
| 94087 | P6 | FOPDT | 1.36 | 1.68 | 2.05 **inapte** |
| 94132 | P6 | FOPDT | 1.36 | 1.69 | 2.06 **inapte** |
| 94155 | P6 | FOPDT | 1.36 | 1.63 | 2.05 **inapte** |
| 94189 | P6 | FOPDT | 1.35 | 1.67 | 2.01 **inapte** |
| 94212 | P6 | FOPDT | 1.40 | 1.74 | 2.09 **inapte** |
| 95046 | P6 | SOPDT | 1.34 | 1.59 | 2.08 **inapte** |
| 95047 | P6 | SOPDT | 1.35 | 1.61 | 1.85 |
| 95063 | P3 | SOPDT | 1.32 | 1.51 | 1.81 |
| 95069 | P2 | SOPDT | 1.17 | 1.29 | 1.38 |
| 95082 | P3 | SOPDT | 1.16 | 1.26 | 1.33 |
| 95083 | P2 | SOPDT | 1.17 | 1.27 | 1.45 |
| 95099 | P6 | FOPDT | 1.35 | 1.55 | 1.89 |
| 95104 | P2 | FOPDT | 1.40 | 1.88 | 2.18 **inapte** |
| 95117 | P3 | SOPDT | 1.24 | 1.43 | 1.62 |
| 95136 | P3 | SOPDT | 1.18 | 1.23 | 1.29 |
| 95140 | P2 | SOPDT | 1.14 | 1.23 | 1.29 |
| 95152 | P2 | SOPDT | 1.32 | 1.68 | 1.89 |
| 95203 | P2 | SOPDT | 1.23 | 1.37 | 1.48 |

## Lecture
- **54 réglages recommandés, 0 instable, 0 perte majeure (Ms max 2,18)** ; aucun refus ni abstention nouveau sur ces cas. Avant : 2 réglages robustes et 6 équilibrés inaptes, 3 boucles instables (95069 équilibré/performance, 95136 performance) et des Ms jusqu'à 39,7.
- **Robuste et équilibré : 0 inapte sur 18.**
- **Performance : 7 inaptes sur 18 restent marginaux (Ms 2,01–2,18)** : les 5 cas P6 en bruit blanc (FOPDT retenu pour un procédé à zéro à phase non minimale, erreur structurelle : mécanisme M-B de F36a, que la boîte de retard ne corrige pas), 95046 (P6, 2,08) et 95104 (P2, FOPDT, 2,18). L'objectif « Performance » n'a pas de marge entre sa limite de réglage et la limite d'ineptie (2,0) : aucune marge n'a été ajoutée (consigne : pas de marge arbitraire) ; ce résidu est publié, de l'ordre de 0,1 % des recommandations de performance sur F36c.
