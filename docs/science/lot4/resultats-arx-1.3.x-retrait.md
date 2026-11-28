# `arx 1.3.x` (état initial estimé) — RETIRÉE ; `arx 1.1.1` en service

Pré-enregistrement : addendums 3, 4 et 4b de `protocole-critere-arx-automatique.md` (commits antérieurs aux exécutions). Données : `resultats-arx-1.3.2-retrait.json`, script `tests/reference/real_data/arx_version_study.py`, graines neuves 6000–6199 (200 cas par cellule, populations synthétiques à vérité de structure connue). Correctif retiré, conservé : `candidat-arx-1.3.x.patch`.

## Chronologie (tout est publié)
1. **1.3.0** (état initial estimé, tous les états du filtre) : critères (a)–(d) satisfaits sur graines 5000–5199 (P2 : 76,0 → 87,0 % à σ = 0,01) ; adoptée.
2. **Défauts constatés après adoption par la CI et des mesures complémentaires** : (i) exception NaN (pôle exactement égal à 1) remontée comme `fit_data` ; (ii) **régression de performance** : test d'intégrateur 0,6 s → 54 s, 13 288 évaluations du solveur contre 135, calcul ARX de l'interface dépassant le délai de 40 s du contrôle graphique (run 422 et son relancement en échec). **Ma vérification d'adoption ne mesurait pas ce cas.**
3. **1.3.2** (états de nuisance restreints aux `na` premiers + repli près d'un pôle unité) : performance rétablie (test d'intégrateur 0,5 s, suite 212 s), **mais critère (a) NON satisfait** sur graines neuves :

| Puissance SOPDT adéquat (limite 10 % de l'étendue) | `arx 1.1.0` | `arx 1.3.2` |
|---|---|---|
| σ = 0,01 | 76,5 % | 70,0 % |
| σ = 0,04 | 86,5 % | 82,5 % |
| σ = 0,10 | 90,0 % | 87,5 % |
Faux positifs de structure (P3, P4) et S03 : inchangés. La restriction aux `na` états fait perdre le bénéfice et dégrade même la puissance.

## Décision (conforme au pré-enregistrement)
**La 1.3.x est retirée.** `engine/arx.py` revient à l'algorithme de la 1.1.0, version **1.1.1** : mêmes décisions, avec en plus la garde défensive (point de départ non fini ou refus du solveur : pas de raffinement, jamais une exception) et trois tests de non-régression. Les 536 tests du moteur passent. Les résultats favorables de la 1.3.0 sur graines 5000–5199 restent publiés (`resultats-variante-etat-initial.md`) avec cette décision de retrait : ils ne sont pas effacés.
**Reste ouvert** : l'abstention résiduelle de la porte ARX (≈ 24 % des SOPDT adéquats à σ = 0,01) ; une estimation de l'état initial qui soit à la fois efficace, identifiable et bornée en coût (par exemple une contrainte d'identifiabilité ou une régularisation) est une piste, **non étudiée**. Aucune adoption sans nouvelle vérification pré-enregistrée incluant **le temps d'exécution sur plusieurs types de données (échelons, intégrateurs, séquences pseudo-aléatoires)**.
**Leçon** : une vérification d'adoption doit mesurer le coût de calcul et le comportement sur des données de nature différente, et l'intégration continue sous Windows en est le garde-fou : c'est elle qui a révélé le défaut.
