# Instruction individuelle des inaptes de F35 (F36a) — résultats

Protocole : `protocole-instruction-inaptes-F35-F36a.md` (diagnostique, sans critère d'adoption, commit 0aa5f29). Scripts : `diag_f35.py`, `cf_f36a.py` (576 lignes, 0 doublon, 0 plantage), `diag_f36a2.py`. Chiffres : `instruction-inaptes-F35-F36a.json`. Synthétique uniquement ; non qualifié industriellement.

## 1. Classement descriptif (défini ici, sans valeur de décision)
Inapte = instable ou Ms vrai > 2,0 (définition historique de F35, inchangée). Classes : **marginal** 2,0 < Ms ≤ 2,5 ; **perte majeure** Ms > 2,5 (stable) ; **instabilité** (boucle vraie instable). 16 cas sur 18 rejoués intégralement ; **94212 et 95152 ne se rejouent pas dans `diag_f36a2.py`** (`ValueError: fit_baseline` : le rejeu M0 refuse l'essai de ligne de base ; non instruits par M0) mais leur diagnostic F35 (`diag_f35.py`) est complet : tous deux inaptes en *performance* seulement (Ms 2,09 et 2,17, marginaux), robuste/équilibré sûrs.

Réglages inaptes parmi les 16 cas rejoués (24 + 2 non rejoués = 26 réglages) :
| Objectif | marginal | perte majeure | instabilité |
|---|---|---|---|
| robuste (2) | 0 | 2 | 0 |
| équilibré (6) | 2 | 3 | 1 |
| performance (16 rejoués + 2) | 10 (+2) | 4 | 2 |

**Deux procédés vrais** (95069 P2, 95136 P3) donnent des boucles instables (3 réglages : 95069 équilibré et performance, 95136 performance) et des Ms de 6,5 (robuste, 95069), 7,9 (équilibré, 95136) et 39,7 (95136 performance). Les deux concernent des SOPDT en AR(1). Le **critère d'instabilité bloquant** s'applique à ces cas dès F36b.

## 2. Cas par cas (réglages inaptes)
| Cas | Vérité | Modèle | Objectif | Ms vrai | Classe | Ms avec les vrais paramètres, même boîte | Variation estimée / minimale sûre v* | Couverture (erreur boîte/vraie, bande de coupure) | Ms sommets / intérieur de la boîte | Retard max boîte / vrai |
|---|---|---|---|---|---|---|---|---|---|---|
| f35a 94087 | P6 | FOPDT | performance | 2.05 | marginal | 1.93 | 0.072 / 0.13 | 2.4 | 1.87 / 1.81 | 11.88 / 12.43 |
| f35a 94132 | P6 | FOPDT | performance | 2.06 | marginal | 2.06 | 0.085 / 0.14 | 2.4 | 1.91 / 1.84 | 24.64 / 24.68 |
| f35a 94155 | P6 | FOPDT | performance | 2.05 | marginal | 2.0 | 0.044 / 0.06 | 1.6 | 1.97 / 1.94 | 76.34 / 79.24 |
| f35a 94189 | P6 | FOPDT | performance | 2.01 | marginal | 1.92 | 0.088 / 0.13 | 2.3 | 1.88 / 1.81 | 1.48 / 1.56 |
| f35b 95046 | P6 | SOPDT | balanced | 2.55 | majeure | 1.36 | 0.107 / 0.19 | 3.8 | 1.63 / 1.58 | 0.34 / 0.76 |
| f35b 95046 | P6 | SOPDT | performance | 3.36 | majeure | 1.44 | 0.107 / 0.27 | 4.4 | 1.79 / 1.72 | 0.34 / 0.76 |
| f35b 95047 | P6 | SOPDT | performance | 2.21 | marginal | 1.29 | 0.431 / None | 0.3 | 1.7 / 1.55 | 1.80 / 2.79 |
| f35b 95063 | P3 | SOPDT | performance | 2.29 | marginal | 1.73 | 0.084 / 0.18 | 3.7 | 1.82 / 1.77 | 18.93 / 35.74 |
| f35b 95069 | P2 | SOPDT | robust | 6.53 | majeure | 1.23 | 0.062 / 0.3 | 15.4 | 1.31 / 1.3 | 0.11 / 1.02 |
| f35b 95069 | P2 | SOPDT | balanced | 2.47 | instable | 1.41 | 0.062 / 0.5 | 18.7 | 1.57 / 1.55 | 0.11 / 1.02 |
| f35b 95069 | P2 | SOPDT | performance | 1.58 | instable | 1.59 | 0.062 / None | 18.7 | 1.7 / 1.67 | 0.11 / 1.02 |
| f35b 95082 | P3 | SOPDT | balanced | 2.24 | marginal | 1.2 | 0.373 / 0.39 | 1.0 | 1.58 / 1.44 | 0.06 / 0.64 |
| f35b 95082 | P3 | SOPDT | performance | 2.73 | majeure | 1.24 | 0.373 / 0.49 | 1.0 | 1.77 / 1.57 | 0.06 / 0.64 |
| f35b 95083 | P2 | SOPDT | balanced | 2.52 | majeure | 1.34 | 0.049 / 0.19 | 8.1 | 1.52 / 1.5 | 0.52 / 1.89 |
| f35b 95083 | P2 | SOPDT | performance | 5.03 | majeure | 1.49 | 0.049 / 0.31 | 10.4 | 1.78 / 1.75 | 0.52 / 1.89 |
| f35b 95099 | P6 | FOPDT | performance | 2.13 | marginal | 1.77 | 0.126 / 0.17 | 1.7 | 1.84 / 1.75 | 2.94 / 3.79 |
| f35b 95104 | P2 | FOPDT | performance | 2.18 | marginal | 1.41 | 0.155 / 0.24 | 1.4 | 1.81 / 1.66 | 2.71 / 8.15 |
| f35b 95117 | P3 | SOPDT | performance | 2.02 | marginal | 1.84 | 0.029 / 0.07 | 2.0 | 1.93 / 1.92 | 5.63 / 6.32 |
| f35b 95136 | P3 | SOPDT | robust | 2.54 | majeure | 1.25 | 0.061 / 0.22 | 8.6 | 1.29 / 1.28 | 0.31 / 2.64 |
| f35b 95136 | P3 | SOPDT | balanced | 7.92 | majeure | 1.41 | 0.061 / 0.4 | 8.6 | 1.56 / 1.54 | 0.31 / 2.64 |
| f35b 95136 | P3 | SOPDT | performance | 39.72 | instable | 1.55 | 0.061 / 0.5 | 8.6 | 1.69 / 1.67 | 0.31 / 2.64 |
| f35b 95140 | P2 | SOPDT | balanced | 2.24 | marginal | 1.27 | 0.176 / 0.2 | 2.4 | 1.55 / 1.49 | 0.14 / 0.60 |
| f35b 95140 | P2 | SOPDT | performance | 2.86 | majeure | 1.32 | 0.176 / 0.3 | 2.7 | 1.7 / 1.62 | 0.14 / 0.60 |
| f35b 95203 | P2 | SOPDT | performance | 2.09 | marginal | 1.5 | 0.185 / 0.21 | 1.4 | 1.87 / 1.76 | 18.66 / 28.02 |

(v* = plus petite variation uniforme qui rend le réglage sûr sur le procédé vrai, recherchée jusqu'à 0,5 ; « None » : non trouvée.)

## 3. Mécanismes démontrés (et non démontrés)
**M-A — Sous-estimation de l'incertitude de retard (estimation, pas règle de réglage).** Dans les 10 cas SOPDT le retard maximal de la boîte vaut 0,09 à 0,89 fois le retard vrai (médiane ≈ 0,4). Sur les 9 cas à sous-estimation marquée (< 0,7), 7 ont un rapport de couverture ≥ 2 dans la bande de coupure (jusqu'à 18,7) ; les 2 autres (95047, 95082) ont une boîte large (variation estimée 0,43 / 0,37) et un rapport ≤ 1 : la sous-estimation du retard n'y explique pas seule l'échec. Preuve de causalité : **avec les paramètres vrais dans la même boîte (M0), 23 des 24 réglages rejoués sont sûrs** (Ms ≤ 2,0) : le réglage SIMC + évaluation sur boîte n'est pas en cause là, c'est le **modèle identifié** (retard sous-estimé jusqu'à 0,06–0,12 × le vrai pour 95069/95082/95136) qui l'est. Sept SOPDT sur dix s'ajustent sur la borne τ₂ = τ (écart < 1 %), le retard compensant la dynamique non séparée ; l'intervalle de retard est alors minuscule (ex. 95069 : [≈0 ; 0,11] pour un vrai de 1,02, vérité hors intervalle) et la boîte est proportionnelle à ce retard sous-estimé (erreur-type de retard absente pour SOPDT, fraction × retard). **Le lien de causalité entre « ajustement sur la borne » et sous-estimation n'est pas démontré** ici (corrélation, 7/10) ; il le sera par F36b (ajustement contraint ou profil de vraisemblance).
**M-B — Zéro à phase non minimale non représenté (structure), bruit blanc.** Les 5 inaptes de F35a (P6, FOPDT retenu) sont tous en *performance*, Ms 2,01–2,09, marginaux : la boîte couvre l'erreur vraie à ×1,6–2,4 (ratio > 1) mais l'**objectif performance n'a aucune marge** (limite de réglage 2,0 = limite d'ineptie), et le modèle FOPDT d'un procédé à zéro RHP ne se fait pas détecter à SNR 20 : avec SNR 5000 la porte s'abstient 57/64 fois (V3) — la porte *sait* détecter l'erreur structurelle quand le bruit ne la masque plus. Avec les vrais paramètres et la même boîte, 94132 reste inapte (2,06) : la boîte de paramètres ne contient pas la forme de l'erreur de phase.
**M-C — Bruit coloré : événements de queue d'estimation propres à la réalisation.** Rejoués avec de nouvelles graines (V2), les procédés AR(1) donnent 0/19 (P3), 1/17 (P2), 1/21 (P6) inaptes recommandés ; V4 : 0 : le taux d'inaptes en AR(1) est donc faible mais non nul, par queues d'estimation, pas un biais systématique du réglage. 
**Non démontrés / écartés :** (i) l'évaluation aux seuls sommets : écart sommets–intérieur ≤ 0,20 de Ms (max), sans changement de classe (**hypothèse « sommets insuffisants » non étayée**) ; (ii) propagation de l'incertitude du second pôle : F13 (D1 ≡ D0) la jugeait sans effet, non réexaminée ; (iii) le K1 (clamp 0,999) n'est pas impliqué dans les 3 instabilités (non testé individuellement) ; (iv) le rôle de la durée d'acquisition : non isolé (L3–L5 et 8, mélangés).
**Cas où la boîte couvre mais Ms > limite (95047, 95082) :** 95047 (couverture 0,3, Ms vrai 2,21 contre sommets 1,70) : l'erreur vraie est plus petite que l'enveloppe de la boîte en amplitude mais en phase (P6) la forme du défaut échappe à la boîte ; 95082 : couverture 1,0, v* 0,39–0,49 contre estimée 0,37 : marginal sur l'estimation.

## 4. Limites de l'estimation d'incertitude actuelle (constats, non corrections)
1. Aucune erreur-type de retard pour SOPDT (`standardErrors=None`) : la demi-largeur de la boîte vaut fraction × retard estimé, **relatif** : un retard sous-estimé produit une boîte étroite qui l'est autant.
2. `delayIntervalSeconds` de FOPDT/SOPDT vaut `[retard, retard + onset_interval]` (`fopdt.py:161-162`) : c'est l'**incertitude exogène de l'instant de début détecté** (résolution temporelle), **non un intervalle statistique du retard ajusté** ; seule sa borne haute entre dans la boîte (`guided_payload`). L'incertitude du retard due à l'identification (compromis retard/second pôle, bruit coloré) n'est donc représentée nulle part pour ces familles (constat de code, vérifié ligne à ligne ; à calibrer en F36b-D1).
3. Variation estimée = max(erreur de validation relative, variation inter-essais) : mesure l'écart de prédiction, non l'erreur de procédé dans la bande de coupure (rapport de couverture jusqu'à 18,7 observé).
4. Boîte en paramètres (gain, τ, retard) : n'inclut pas la forme de l'erreur d'un zéro RHP ou d'un second pôle.
5. Évaluation aux sommets : équivalente à l'intérieur ici (≤ 0,20 de Ms) ; réserve limitée à cet échantillon.

## 5. Conséquence pour la suite
Aucun seuil ni marge modifiés. Le diagnostic oriente F36b (à pré-enregistrer avant tout code) vers : (a) incertitude de retard et de paramètres estimée **par le procédé d'identification** (profil de vraisemblance / ensemble de modèles à prédiction d'erreur : Bombois, Gevers *et al.*), non proportionnelle à l'estimation ; (b) vérification de la boucle sur l'ensemble d'incertitude et **refus automatique de « robuste »** si non démontrée (validation orientée commande, Gevers–Bombois–Codrons–Scorletti–Anderson) ; (c) extension de l'ensemble de modèles (zéro RHP) ou abstention justifiée. Critère bloquant : toute instabilité parmi des réglages déclarés robustes.
