# Résultats — échecs d'identification et tolérance de mesure automatique (2026-11-29)

Protocole figé avant le code et l'exécution : `protocole-tolerance-automatique.md` (commit 635b259 précédé du protocole). Aucun critère modifié après coup. Données synthétiques ; ni validation expérimentale ni qualification industrielle.

## 1. Analyse des 18,4 % d'échecs d'identification (validation du wrapper, 8 400 cas ; descriptif, aucune règle changée)
| Cause | Nombre | Nature |
|---|---|---|
| `fit_response` : réponse ≤ 4 × tolérance | 903 (58 %) | **qualité des données** : presque tous au SNR 10 (réponse ≈ 10 σ pour une exigence de 12 σ) ; règle du moteur cohérente avec la tolérance déclarée, **refus justifié** par cette règle |
| `fit_baseline` : excursion de bruit blanc stationnaire au-delà de 3 σ | 494 (32 %) | **artefact du choix de la tolérance** : la théorie prédit 8,1 % de refus pour deux essais de 20 points avec une tolérance de 3 σ (mesuré 6,7–9,8 % selon la famille) ; ni défaut de donnée ni de méthode |
| `fit_baseline` : bruit blanc mais Grubbs 1 % dépassé | 94 | faux positifs attendus du test de Grubbs lui-même (≈ 1 % par essai) pour 89 d'entre eux (familles à bruit blanc) ; 5 en P4 |
| `fit_baseline` : bruit coloré / dérive (P4) | 55 + 5 | **non-stationnarité réelle** de la ligne de base : refus **justifiés** |
| `fit_solver`, autre erreur numérique | **0** | **aucun défaut numérique ou algorithmique observé** |
Conclusion : le taux d'échec de 18,4 % reflète pour l'essentiel (i) la qualité de données au SNR 10 et (ii) une tolérance saisie à 3 σ qui refuse ≈ 8 % des lignes de base parfaitement stationnaires. Il ne reflète pas un défaut de l'identification. **Aucune règle de validation n'a été assouplie.**

## 2. Expérience de la tolérance automatique (Grubbs, α = 1 % par essai), 2 800 cas frais (indices 4000–4079)
R = tolérance de l'étude (3 σ vrai, un choix d'oracle) ; N = tolérance automatique sans la vérité (médiane 3,2 σ, P5–P95 : 2,35–4,0 σ). Mêmes règles du moteur, même porte, même réglage de référence.
| Critère | Résultat | Verdict |
|---|---|---|
| **C1** faux refus `fit_baseline` (bruit blanc, SNR ≥ 20) | N : 18/1 920 = **0,94 %** (borne sup. 1,48 %) contre R : **7,9 %** (9,2 %) ; seuil ≤ 3 % | **satisfait** (la théorie annonçait ≤ 2 %) |
| **C2** sécurité des 186 cas nouvellement identifiés | **9 réglages inaptes = 4,8 %**, borne sup. de Clopper-Pearson **9,0 %** > 5 % ; sous-population « porte franchie » : 0/52 (borne 6,8 %, effectif < 100 : sans conclusion) | **ÉCHEC** |
| **C3** P4 (dérive/bruit coloré), identifiés par les deux : N − R | 0,000 (IC [0 ; 0]) ; taux d'inaptes parmi les identifiés par N : 20/362 | satisfait |
| **C4** pas de perte | 137 cas identifiés par R et refusés par N = **4,9 %** (borne sup. 5,8 %) > 3 % | **ÉCHEC** |
| C5 (information) | identification : 2 348 (N) contre 2 299 (R) sur 2 800 ; **par SNR** — 10 : 164 contre 242 ; 20 : 519 contre 511 ; 50 : 559 contre 523 ; 200 : 552 contre 519 ; 1 000 : 554 contre 504 | information |
**Décision : la tolérance automatique n'est PAS adoptée comme valeur par défaut** (C2 et C4 non satisfaits) ; la saisie manuelle reste la seule voie dans l'application. L'opération `suggest_tolerances` reste disponible dans le moteur (contrat révision 8, testée) comme **outil d'information** — elle n'est branchée à aucun écran.

## 3. Lecture sans masquer les échecs
- **Gain réel** : à SNR ≥ 50 la tolérance automatique identifie ≈ 33–50 cas de plus sur 560 (jusqu'à +9 % de cas) sans réglage inapte parmi les nouveaux cas hors P4/P5 (0/124 : 186 nouveaux dont 41 en P4 et 21 en P5) ; les 9 inaptes nouveaux sont **5 en P4 au SNR 10** (bruit coloré à bas SNR) et **4 en P5** : les familles déjà identifiées comme à risque dans l'étude du wrapper. Ce n'est pas un critère d'adoption après coup : C2 est un critère poolé figé et il échoue.
- **Perte réelle** : 113 des 137 cas perdus sont au SNR 10 (22 au SNR 20) : la tolérance automatique (médiane 3,4 σ chez les perdus, contre 3 σ de R) relève mécaniquement l'exigence de réponse « 4 × tolérance » ; 90 de ces cas perdus avaient une porte franchie et seulement 4 un réglage inapte. **C'est un coût de disponibilité réel** que le critère C4 était justement conçu pour détecter.
- **Cause racine commune** : le moteur applique **une seule tolérance** à deux questions différentes (la ligne de base est-elle stationnaire ? la réponse est-elle assez grande ?). Une tolérance qui corrige la première pénalise la seconde. Hypothèse pour une **nouvelle étude pré-enregistrée** (pas adoptée ici) : séparer les deux règles dans `read_step` (stationnarité par Grubbs ; détectabilité de la réponse par un test sur le plateau final plutôt que par le pic bruité), avec critères nouveaux figés avant exécution. Aucune de ces modifications n'est faite : toute relaxation de `fit_response` exigerait de montrer que la porte de validation et l'incertitude du réglage protègent aux SNR bas.
- **Aide à l'utilisateur sans nouvelle règle** : quand `fit_response` refuse, le moteur sait dire quel facteur d'amplitude d'échelon serait nécessaire (`stepAmplitudeFactorNeeded`, médiane 1,11 au SNR 10) ; l'intégration de ce message dans l'interface fait partie de la priorité 3.

## Limites
Synthétique ; R est un oracle (le vrai σ) plus favorable que l'utilisateur réel ; aucun jeu réel dans cette expérience ; effectifs par famille modestes (80 par cellule) ; les 7 familles n'ont pas toutes la même exposition au bruit coloré. Reproduction : `run_tolerance.py`, `analyze_tolerance.py`, `analyze_identification_failures.py`, tests `engine/test_tolerance_suggestion.py` ; données `donnees-recourse/`.
