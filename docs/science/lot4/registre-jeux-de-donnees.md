# Registre versionné des jeux de données (protocole §3–§6) — v1.0.0 du 2026-11-28

Données complètes : `registre-jeux-de-donnees.json` (24 champs par jeu). **Aucune donnée brute n'est versionnée.**

| Id | Jeu | Version | Licence | Accès | Intégrité | Boucle | Ensemble prévu |
|---|---|---|---|---|---|---|---|
| S01 | Two-Tank Water System (Univ. A Coruña), 10.5281/zenodo.23529910 | **v2.0** (2026-10-21) | CC BY 4.0 (API + README) | **téléchargé** | MD5 officiel = calculé (`3a70e0b3…`), archive intègre, CHANGELOG v2.0 lu | fermée (PID adaptatif) | A/B/C par essai, jamais D |
| S02 | Dual-Phase Gas-Liquid TMP (Mendeley), 10.17632/r92bsc5ksw.2 | annoncée v2 | annoncée CC BY 4.0, **non confirmée** | **inaccessible** (DOI résolu, notice et fichiers non lisibles) | non vérifiable | — | à décider |
| S03 | Cascaded Tanks Benchmark (4TU), 10.4121/12960104.v1 | 1 (2020-09-21) | **CC BY-SA 4.0** (API + JSON-LD) | **téléchargé** | MD5 officiels = calculés pour les 2 fichiers, archive intègre | ouverte | C, séparation estimation/test des auteurs |
| S04 | Coupled-Tank D-Stabilization (CEFET-MG), 10.5281/zenodo.19856119 | v1.0.0 (2026-04-28) | CC BY 4.0 (API) | **téléchargé** (6 fichiers) | MD5 officiels = calculés (6/6) | ouverte (PRBS 10 niveaux) | A ou B |
| S05 | DaISy (KU Leuven) | non vérifiée | non vérifiée | **inaccessible** (connexion réinitialisée par l'origine) | — | — | à décider |
| S06 | IFT vannes papillon, 10.5281/zenodo.23493909 | publié 2026-10-20 | CC BY 4.0 (API) | téléchargé par l'agent | MD5 déclaré vérifié par l'agent (non recalculé ici) | fermée | C hors domaine |

## Constats vérifiés
- **S01** : la v2.0 corrige Ki/Kd et `Valve_Closure_pct` (CHANGELOG) ; la v1.0 est écartée comme imposé. Les signaux mesurés sont identiques à la v1.
- **S03** : CC BY-SA impose le partage dans les mêmes conditions : ne pas intégrer au dépôt.
- **S04** : **incohérences à lever avant usage** — `operational_parameters.json` donne des unités « mm » et des clés `h3_op`/`h4_op`, alors que le README parle de `h1`/`h2` en cm ; période annoncée 4 s, ~3,85 s observée dans `complete_data.csv`.
- **S02 et S05** : non vérifiés. Rien n'a été téléchargé ni supposé. Je n'ai pas contourné le blocage.

## Ensembles A / B / C / D (§6) — état
- **A développement, B calibration, C validation intermédiaire** : possibles avec S01, S03, S04 en séparant par **essai ou campagne** (jamais par lignes d'un même fichier). La règle de répartition sera figée et commitée AVANT tout usage.
- **D validation finale à l'aveugle : non réalisable à ce stade.** S01, S03, S04 sont publics, avec publications et résultats accessibles, et j'ai déjà lu leur structure : ils ne peuvent pas être aveugles. Aucune validation à l'aveugle n'est revendiquée. Il faut un évaluateur sans accès aux références et des données conservées hors du dépôt de développement (voir `audit-protocole-validation.md`).

## Sources complémentaires (§3)
Pression, débit, température, dosage/chloration, échangeurs, intégrateurs, temps morts importants, multivariables, cascade : seule la liste de recherche existe (l'agent a examiné 13 requêtes Zenodo, voir `donnees-reelles-preparation.md`). Diversité de procédés actuellement couverte : **niveau uniquement** (S01, S03, S04) ; **la pression, la température, le débit, les intégrateurs et les procédés à fort temps mort ne sont pas couverts par des données téléchargées et contrôlées.**

## Addendum 2026-12-08 — recherche de jeux publics à échelons en boucle ouverte (mandat de finalisation §5) : deux jeux inspectés, **écartés avant tout calcul**
Recherche par l'API Zenodo (requêtes : step response / FOPDT / lab control / flow loop), accès libre, licences relevées. Seuls deux jeux de procédé réel en boucle ouverte ont été trouvés ; aucun n'a servi à une évaluation.
| Id | Jeu | Licence | Intégrité | Constat d'inspection | Décision |
|---|---|---|---|---|---|
| S07 | Distillation column pilot plant open loop dataset, 10.5281/zenodo.22763516 (Manipal, 2026-09-15) | CC BY 4.0 | MD5 officiel = calculé (`fdcef796…`) | 4 fichiers Excel d'**une seule colonne** (température de plateau, 140 000–180 001 lignes) : **ni entrée (courant de chauffe, débit de reflux), ni horodatage, ni période d'échantillonnage, ni unités** | **Écarté** : provenance/unités insuffisantes, identification impossible sans entrée |
| S08 | Open loop dataset of Batch Reactor MISO, 10.5281/zenodo.22689367 (Manipal, 2026-09-10) | CC BY 4.0 | MD5 officiel = calculé (`b3335227…`) | 7 201 lignes à 0,5 s, **deux entrées (courant de chauffe, débit de refroidissement) qui changent ensemble** puis en rampes ; pas d'échelon isolé | **Écarté pour la chaîne par échelons** (même situation que TCLab : refus attendu, pas un cas d'acceptation) ; utilisable seulement pour l'ARX MISO, hors périmètre |
Un troisième jeu (CSTR, PRBS multi-niveaux, 10.5281/zenodo.22753301) excite **quatre actionneurs simultanément** : non adapté au SISO. **Conclusion** : aucun jeu public indépendant à échelons isolés n'a pu être obtenu ; le cas d'**acceptation réelle** de la chaîne FOPDT/SOPDT reste **à produire** par le protocole de qualification physique (`docs/validation/protocole-qualification-physique.md`), et la validation sur données réelles reste limitée aux cas de refus justifié (TCLab, S03) et à l'ARX (S04). Aucune donnée brute n'est versionnée.

## Addendum 2026-12-08 (2) — F38 : enregistrements TCLab publiés (Kantor, Notre Dame)
`step-test-data.csv` : refus `fit_time` (horodatage 0,0 dupliqué, une seule ligne de base, un seul échelon). `tclab-data.csv` : refus `fit_step` (entrée constante). Réels mais non conformes à la chaîne ; licence des données non établie, rien de versionné. Détail : `resultats-donnees-reelles-F38.md`. Le cas d'acceptation réelle reste ouvert (qualification physique).

## Addendum 2026-12-08 (3) — F39 : TCLab réel à plusieurs échelons (Zenodo 24168803, CC BY 4.0)
Enregistrements bruts d'un kit TCLab (ambiante et firmware documentés). `expA` (échelons 35/55/15 %) et `expC` (multi-niveaux) : **0 acceptation sur 20 paires**. `expA` : palier initial sur une seule marche de quantification → bruit mesuré nul, critère RMSE ≈ 1,4·10⁻¹¹ impossible (limite identifiée d'ORIAS, correction non introduite) ; `expC` : essais plus courts que la constante de temps. Détail : `resultats-donnees-reelles-F39.md`. Cas d'acceptation réelle toujours manquant.

## Addendum 2026-12-09 — F40 : fichiers DaISy fournis par l'utilisateur (provenance non vérifiée)
`heating_system` (5 échelons mais paliers non établis → 5 rejets `fit_response`), `cstr` (excitation par blocs aléatoires, sorties lisses : simulation présumée → `fit_step`), `distill2` (aucune entrée identifiable : exclu). **0 acceptation.** Détail : `resultats-donnees-reelles-F40.md`. Cas d'acceptation réelle toujours manquant ; piste distincte : identification sur séquence complète (ARX) à pré-enregistrer à part.

## Addendum 2026-12-09 (2) — F41 : `exchanger.dat` (DaISy fourni, provenance non vérifiée)
Excitation pseudo-aléatoire (3 685 changements de MV sur 4 000 lignes) : refus `fit_step`, 0 acceptation. Détail : `resultats-donnees-reelles-F41.md`.

## Addendum 2026-12-09 (3) — F42 : ARX en production sur exchanger, heating_system, cstr
12 décisions (4 couples × limites 5/10/20 %) : **0 accepté** ; résidus non blancs (lag-1 0,37–0,996) et corrélés à l'entrée. Erreurs de simulation parfois faibles (≈ 3–4 % de l'étendue) mais porte de validation non satisfaite. Détail : `resultats-donnees-reelles-F42.md`.
