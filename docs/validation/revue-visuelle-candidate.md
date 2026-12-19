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

## Vérification du 19 décembre 2026 — courbes Lambda et SIMC

**SCI-002 et SCI-003, MKR-SPEC-001 §§7–9.** Le risque est de confondre deux réglages identiques avec une duplication de série. La capture seule ne les départage pas. Reproduction avec `python -m unittest discover -s engine -p test_pi_comparison_scenario.py -v`, à partir du moteur de `8631173`. Les données sont synthétiques.

- Deux CSV distincts reproduisent `SaveStepAsync` et les essais des 7 et 8 janvier de `short-delay-study.txt` (échelons +2 et −1,5 %, 60 points par essai à une seconde d’intervalle). L'identification retrouve K = −3 bar/%, τ = 4 s et θ = 0,5 s à 10⁻⁶ près. Le retard reste sous le pas de mesure.
- Dans la comparaison PI de `pi_tuning.py`, λ = 12 s donne Kp = τ / [K (λ + θ)] = −8/75 %/bar. Lambda prend Ti = τ et SIMC prend Ti = min(τ, 4 (λ + θ)) = 4 s. Le seuil vaut 50 s. Voir [le réglage PI](../science/pi-fopdt.md) et [la simulation](../science/simulation-pi.md). La clé historique `imc` désigne Lambda dans ce parcours.
- Scénario de `tests/windows/screenshots.ps1`, étape 11. Échelon de 1 bar, commande entre −5 et +5 %, sans perturbation, pas de 1 s sur 120 s. Les 121 points coïncident et les indicateurs reproduisent l'affichage à quatre chiffres significatifs. IAE = 12,499845 bar·s, dépassement nul, réponse à ±5 % en 34 s. Les avertissements `delay_resolution` et `coarse_sample` sont présents.
- À τ = 50 s les réglages coïncident encore. À τ = 100 s, imposé directement avec K et θ nominaux, Ti vaut 100 s pour Lambda et 50 s pour SIMC. La différence de commande SIMC moins Lambda au deuxième échantillon découle de l'intégration rectangulaire de la première erreur. Elle vaut (−8/3) × (1/50 − 1/100) = −2/75 %, vérifiée à 10⁻¹² près (arrondi flottant, aucune saturation). Les PV divergent au point suivant. Cette vérification détecte une commande dupliquée.

**Limites.** La comparaison concerne le PI exploratoire. Aucun changement de formule, de critère de refus ou de réglage guidé. Le message compare exactement les deux couples Kp et Ti sauvegardés, indépendamment des arrondis à l'écran. Le test Windows de `transfer.ps1` vérifie la note et les libellés sur un autre cas de coïncidence. La reproduction Python ne valide ni le rendu WPF ni un bloc réel.
