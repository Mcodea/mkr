# Protocole N37 — non-régression de K-B sur les campagnes anciennes (F1–F7 et chaîne FOPDT F9–F13)

**Pré-enregistré avant tout code et toute exécution (2026-12-07).** Suite de `protocole-non-regression-K-B-N36.md` (limite : « F1/F2/F4–F7 et les campagnes FOPDT restent non rejouées »).

## Constats préalables (lus dans le code, vérifiés par `git diff 1799124 HEAD` vide sur les bancs)
- Moteur **avant** K-B : commit `1799124` (parent de l'intégration `f112bd3`). Moteur **après** : tête de branche.
- **Groupe A** — `run_families` (F1), `run_factorial` (F2), `run_factorial3` (F3), `run_nonlinear` (F4), `run_declared` (F5), `run_closedloop` (F6, F7 avec `--f7`) : ils construisent la charge utile de `recommend.calculate` **sans** `delayUncertaintyHalfWidthSeconds` (clé absente = comportement historique, testé). K-B n'ajoute à `fopdt.identify`/`sopdt.identify` que deux champs de rapport inutilisés par ces bancs. **Hypothèse H-A : sorties identiques.** Les politiques historiques ou adoptées que ces bancs fixent sont inchangées.
- **Groupe B** — `run_fitness2` … `run_fitness11` (F9b, F9c, F9d, F10, F10b, F11a/b, F12, F13) : ils passent par `fitness.guided_payload`, qui transmet désormais la clé : leurs sorties **changent attendu** pour les familles FOPDT/SOPDT (boîte de retard plus large).

## Méthode (un seul moteur change : le diff est dû à K-B seul)
Pour chaque banc, un échantillon **reproductible** de clés (graine 37, `random.Random(37).sample` sur la liste canonique ordonnée des cas du banc, **40 clés** par banc ; tout le banc si moins de 40) est calculé **deux fois** par le même pilote (`run_n37.py`), avec le moteur `1799124` (worktree) puis avec le moteur courant, mêmes bancs, mêmes indices d'origine, mêmes graines. Aucun indice ni critère d'origine n'est modifié. Comparaison par `campaign.compare` : discret exact, flottants à 1e-6 ; plantages et lignes manquantes comptés.

## Critères (figés)
- **A-identité (groupe A)** : 0 écart sur les 7 bancs (H-A). Un écart n'est pas toléré silencieusement : instruction de la cause (hors K-B ⇒ flou BLAS comme en N36, démontré par recalcul avec l'ancien moteur sur deux exécuteurs ; sinon défaut à corriger).
- **B-stabilité (groupe B, bloquant)** : aucun réglage **instable** parmi les recommandations du moteur courant (champ `stable` de la vérité du banc), quel que soit l'effectif d'écarts.
- **B-perte (information)** : réglages sûrs de l'ancien moteur devenus refus/abstention ; nouveaux réglages ; inaptes (`inept`) avant/après avec Clopper-Pearson 95 %.
- **Intégrité** : cas attendus = cas lus ; 0 plantage nouveau (un plantage présent dans les deux moteurs est publié) ; 0 doublon.

## Décision (règle figée)
A-identité et B-stabilité satisfaits ⇒ K-B non régressif sur ces campagnes **au niveau de l'échantillon** ; les verdicts d'origine **ne sont pas ré-évalués** (échantillon trop petit pour leurs bornes de Clopper-Pearson, n ≥ 367). Sinon : instruction et nouveau protocole ; aucun seuil modifié.

## Limites
Échantillon de 40 clés par banc (identité vérifiée sur l'échantillon, non démontrée sur la totalité) ; synthétique ; les verdicts d'origine de F1–F7 restent ceux de F15 (politiques adoptées) ; ni boucle fermée sur données réelles ni qualification industrielle. Sur le groupe A l'identité est aussi **argumentée par construction** (clé absente), la mesure confirme.
