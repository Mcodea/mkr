# Revue visuelle des six parcours, thèmes clair et sombre (version candidate)

**Source** : captures réelles de la CI (artefact `ORIAS-captures`, run 48143106225, commit c0b8605, 1366×768 et 1920×1080, thèmes clair et sombre), **lues** par l'agent. Jugement visuel d'un agent : il ne remplace pas la relecture par une personne ni un test sur écran réel.

| Parcours | Clair 1366 | Sombre 1366 | Constats |
|---|---|---|---|
| Acquisition (Données) | lu | lu (écran Projet) | Lisible. **Anomalie corrigée** : le nouveau bouton « Journal des événements d'essai… » resserrait le texte d'aide du pied de page (4 lignes) → libellé de bouton raccourci en « Journal des essais… » (le libellé complet reste dans le menu Projet et l'infobulle). |
| Diagnostic | lu | non relu individuellement | Tableau de qualité lisible ; libellé « Part de temps à une limite physique (saturation) » coupé en bas du volet défilant (défilement disponible). |
| Identification | lu | non relu individuellement | Graphiques larges, paramètres et verdict lisibles ; la ligne « Image exportée. » reste visible (constat antérieur). |
| Réglage PID | lu | lu | Verdict « RÉGLAGE RECOMMANDÉ (théorique) », Ms et limite affichés ; texte d'aide de l'objectif Performance modifié depuis (restriction), non capturé dans ce run. |
| Simulation | lu | non relu individuellement | Graphiques et tableau de comparaison lisibles. |
| Validation / Rapport | lu | Rapport lu | Tableau « Indicateurs de performance et marges » tronqué par le bas du volet (défilement). |

## Complément 2026-12-09 — captures du run 48307365550 (commit 5fc26bd), lues par l'agent
Relues : sombre 1366×768 (Diagnostic, Identification, Simulation, Validation) ; sombre 1920×1080 (Identification, Réglage PID) ; clair 125 % 1366×768 (Identification) ; clair 150 % 1920×1080 (Simulation).
- **Sombre** : contrastes et hiérarchie corrects, graphiques lisibles, pastilles de verdict (MODÈLE ACCEPTÉ) lisibles ; aucun texte illisible constaté.
- **Constats mineurs (non corrigés)** : (1) libellé « Part de temps à une limite physique (saturation) » sur 5 lignes, coupé au bas du volet Diagnostic (défilement) ; (2) ligne résiduelle « Image exportée. » sous le graphique d'Identification (état d'une action précédente du scénario de test, déjà notée) ; (3) volet de droite de Validation coupé en bas (« τ 4 s »), défilement disponible ; (4) à 125 % en 1366×768, les graphiques Commande/Résidus d'Identification sont coupés en bas de la fenêtre (défilement vertical nécessaire) ; à 150 % en 1920×1080 le tableau de comparaison de Simulation est tronqué en bas (défilement). Aucune superposition de textes ni de contrôles inaccessibles constatée.
- **À vérifier, non conclu** : sur le jeu de test d'Identification/Simulation, Lambda (Dahlin) et SIMC affichent des indicateurs identiques (IAE 12,5, 0 dépassement, réponse à ±5 % : 34 s) et des courbes superposées ; cohérent avec le même Ti et une cible comparable sur ce modèle, mais non démontré par cette lecture.

**Non fait** : relecture des captures restantes (clair 1920×1080 des autres parcours, sombre 1920×1080 des autres parcours, 125 % et 150 % en sombre), relecture par une personne, écran physique réel. Le journal des événements d'essai n'avait pas de capture avant le commit suivant (étape `09-journal-essais`, état vide).
