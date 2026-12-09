# Résultats F40 — fichiers DaISy fournis (protocole `protocole-donnees-reelles-F40.md`, exécuté le 2026-12-09)

**Résultat : 0 acceptation. Aucun fichier ne permet à la chaîne actuelle de proposer un modèle ; les refus sont motivés et conformes à l'inspection préalable.**

Empreintes SHA-256 (décompressés) : `heating_system.dat` `3bfbe8424719830870b153067eeff40ebff3afb0204c150ed7103b5d6c1908bc` ; `cstr.dat` `0ffdda8a1b962d377dc34371be105bd9dcaef7fcca40554e666841efeec6b84d` ; `distill2.dat` `837cc6243c0b20080a89a6207c5fb14928ac5cfa922b73a02c4bbab2a3fd5346`. *Erratum* : les empreintes abrégées du protocole (« … ») contenaient des fins de chaîne fautives ; les valeurs ci-dessus font foi (aucun critère concerné).

| Fichier | Couple | Résultat | Motif |
|---|---|---|---|
| `heating_system` | MV=col1, PV=col2 | **refus** | Tolérance PV proposée 56,0 (écart-type de « ligne de base » 14,1 : la ligne de base n'est pas au repos, `responseSufficient=false`). `find_steps` : 5 échelons repérés (lignes 200, 400, 500, 600, 700), **tous rejetés `fit_response`** : réponse non établie avant l'échelon suivant. 0 candidat, 0 paire. |
| `cstr` | col1 → col3 | **refus** `fit_step` | MV changeant toutes les 10 lignes (742 changements) : pas de ligne de base stable ni d'échelon isolé. |
| `cstr` | col1 → col2 | **refus** `fit_step` | Idem. |
| `distill2` | — | **exclu avant calcul** | Aucune entrée identifiable ni échelon (toutes colonnes variables), attribution non documentée. |

## Lecture
- Le refus de `heating_system` est le bon comportement : des échelons appliqués avant l'établissement du régime ne permettent pas d'identifier un gain statique ni un retard sans hypothèse supplémentaire. Ce n'est pas une insuffisance de la chaîne. Une identification **sur l'ensemble de la séquence** (modèle ARX/ARMAX ou simulation d'erreur de sortie) est possible mais relève d'une autre méthode, avec sa propre validation : hors périmètre de ce protocole, à proposer éventuellement dans un protocole distinct (données d'identification et de validation séparées : ici les 5 échelons pourraient servir à découper identification/validation).
- `cstr` ressemble à une **simulation** (sorties lisses sans bruit) : même une acceptation n'aurait pas valu preuve sur données réelles. L'excitation par blocs aléatoires convient à l'ARX, pas à la chaîne par échelons.
- Provenance (nature mesurée/simulée, licence, unités) non vérifiée : site inaccessible ; rien n'est versionné.

Le cas d'acceptation sur données réelles reste **à produire** (protocole physique ou enregistrement avec paliers établis). Sorties brutes : `donnees-recourse/f40.jsonl.gz`.
