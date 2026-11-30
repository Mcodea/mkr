# Protocole pré-enregistré — remplacement de la règle de queue de l'intégrateur par un test statistique (W3) — v1.0, 2026-11-30, AVANT le code et AVANT l'exécution

Origine : directive du 2026-11-30, point 2 — « étudier le remplacement de la règle de queue actuelle par une méthode statistiquement justifiée (bruit, corrélation temporelle, perturbations, durée de l'essai, excitation, incertitude d'identification) ; ne modifier aucun seuil uniquement pour améliorer artificiellement le taux de réussite ». Ce protocole **fige la règle candidate, ses paramètres, les comparateurs, les critères d'adoption et les jeux de données avant toute exécution**. Les résultats, favorables ou non, seront publiés (`resultats-regle-queue-integrateur.md`).

## 1. Règle actuelle (R0) — référence
`engine/integrator.py` : la variation de queue (moyenne des n/8 derniers points − moyenne des n/8 précédents), signée comme le gain, doit dépasser `4 × pvTolerance`, sinon `fit_integrator_tail` (refus) ; sur l'essai de validation, un avertissement. Faiblesses connues : (i) dépend d'une tolérance saisie (sa valeur par défaut vient de l'estimation du bruit de la ligne de base, mais l'utilisateur peut la modifier) ; (ii) ignore l'autocorrélation du bruit ; (iii) ne distingue pas « pente constante » (intégrateur) de « réponse encore en cours d'établissement » (autorégulant lent) ; (iv) le facteur 4 n'est justifié par aucune propriété statistique publiée.

## 2. Règle candidate (R1) — `engine/tail_test.py`, fonction `integrating_evidence`
Entrées : un essai d'échelon lu comme les autres (`read_step`), le retard estimé θ̂ de l'ajustement intégrateur. **Aucun seuil saisi.**
1. Segment utile : échantillons postérieurs à `t_échelon + θ̂`. Moins de 40 échantillons → `insufficient_data` (cause `too_few_samples`).
2. Deux moitiés consécutives H1, H2 de ce segment. Pour chacune : pente MCO s_i, erreur-type **robuste à l'hétéroscédasticité et à l'autocorrélation (Newey & West 1987, noyau de Bartlett, fenêtre m = ⌊4 (n_i/100)^{2/9}⌋, minimum 1, règle usuelle de Newey & West 1994)**, quantile de Student bilatéral à 99 % à n_i − 2 degrés de liberté, noté t.
3. Sortie à trois états (distinction exigée par la directive : absence de preuve, incompatibilité démontrée, insuffisance de données) :
   - **`admissible`** : (a) le signe de s₂ est celui de gain × amplitude et |s₂| ≥ t·SE₂ (la sortie bouge encore à la fin) ; **et** (b) |s₁ − s₂| ≤ t·√(SE₁² + SE₂²) (aucun ralentissement démontré).
   - **`incompatible`** (incompatibilité démontrée avec un intégrateur) : les intervalles à 99 % de |s₁| et de |s₂| sont disjoints avec |s₂| < |s₁| (ralentissement démontré), **ou** s₂ est de signe opposé à celui de gain × amplitude et significative.
   - **`insufficient_data`** : tous les autres cas (la pente finale n'est pas distinguable de zéro ou de s₁ : le bruit, la durée ou l'excitation ne permettent pas de trancher).
4. Aucune constante n'est ajustée : 99 % est la convention déjà employée par le moteur (orientation v2) ; la fenêtre de Newey-West est la règle publiée. **Pour la décision binaire des comparaisons, « admit » = `admissible`.**
Limites déclarées avant exécution : l'erreur-type HAC est connue pour être **libérale en petit échantillon et à forte autocorrélation** (Kiefer & Vogelsang 2005 proposent des valeurs critiques « fixed-b ») ; l'étude le mesure (critère T3) au lieu de le supposer ; une dérive de charge est indiscernable d'un intégrateur en boucle ouverte (cellules « confondues », sans critère).

## 3. Comparateurs
- **R0** : règle actuelle avec `pvTolerance` = tolérance proposée par l'application (`suggest_pv_tolerance`, base Grubbs 99 % de la ligne de base) ; sensibilité à `×0,3` et `×3` rapportée.
- **R2** : critère d'intégrateur de `trial_orientation` (v2 : s₁, s₂ significatives de même signe et égales, erreurs-types MCO **non robustes**) — isole l'apport de l'erreur-type robuste et du retard.
- **R1n** : R1 avec erreur-type MCO classique (variante de contrôle, information).

## 4. Données (synthétiques, indices 8000–8099 : jamais utilisés par une étude précédente)
Générateurs de `run_orientation.py` : autorégulants P1, P2, P3, P6, P1L ; intégrateurs I1 (intégrateur pur + retard) et I2 (intégrateur avec inertie + retard). Facteurs croisés, 100 tirages par cellule :
- durée L ∈ {2, 3, 5, 8} (définition de `run_orientation.py`) ; SNR de la réponse finale ∈ {5, 20, 50, 200} ;
- **bruit** : blanc, AR(1) φ = 0,5, AR(1) φ = 0,9 (variance marginale identique, SNR défini sur l'écart-type marginal) ;
- **perturbation** : aucune ; **dérive de charge** linéaire sur la PV valant d ∈ {2 %, 5 %} de |réponse finale| sur toute la durée (cellules `confondues` : un autorégulant avec dérive est indiscernable d'un intégrateur, rapport d'information sans critère) ; **échelon de perturbation** de charge de 10 % de l'amplitude à mi-essai (information).
Vérité : `integrating` (I1, I2) ; `self_regulating_settled` (|réponse finale − asymptote| ≤ 5 % de l'asymptote : définition de E1) ; `self_regulating_unsettled` (autorégulant non établi : ni faux ni vrai admis, **non compté** dans les critères mais rapporté).

## 5. Critères d'adoption (figés ; Clopper-Pearson 95 %, comparaisons appariées par bootstrap 95 %)
Populations : autorégulants établis avec bruit blanc, L ≥ 5, SNR ≥ 20 (T1) ; intégrateurs, bruit blanc, L ≥ 5, SNR ≥ 50 (T2).
- **T1 fausse admission** (R1 admet un autorégulant établi) : borne supérieure ≤ 1 %.
- **T2 détection** (R1 admet l'intégrateur) : borne inférieure ≥ 90 %.
- **T3 robustesse à la corrélation** : mêmes populations que T1 avec AR(1) φ = 0,9 : borne supérieure de la fausse admission ≤ 1 %. R1n est évalué sur les mêmes cas (information : il doit échouer si l'autocorrélation compte).
- **T4 pas de perte de détection par rapport à R0** (intégrateurs L ≥ 5, SNR ≥ 50, bruit blanc) : borne inférieure de (détection R1 − détection R0) ≥ −1 point.
- **T5 pas de dégradation de sécurité par rapport à R0** (autorégulants établis, L ≥ 5, SNR ≥ 20, tous bruits) : borne supérieure de (fausses admissions R1 − fausses admissions R0) ≤ +1 point.
- **T6 information** : parts `admissible`/`incompatible`/`insufficient_data` par cellule ; fausses admissions et détections de R0 (trois tolérances) et R2 ; cellules `confondues` et `autorégulant non établi` rapportées séparément.
**Adoption** : R1 remplace R0 (dans `integrator.identify`, comme condition de refus ; R0 conservé en avertissement) seulement si T1–T5 sont satisfaits. Si T4 ou T5 échouent, R0 est conservé et le résultat publié. Si T3 échoue, R1 n'est pas adopté tel quel : le résultat est publié et une correction (valeurs critiques fixed-b) fait l'objet d'un **protocole distinct**, pré-enregistré, avant toute nouvelle exécution. Aucun seuil de R1 n'est modifié après la lecture des résultats.

## 6. Limites
Synthétique ; bruit gaussien AR(1) ; procédés linéaires ; aucune donnée réelle d'intégrateur disponible (W7) ; une réussite ne vaut pas qualification industrielle. L'essai de validation (indépendant) garde son rôle propre dans la porte de validation ; R1 ne s'applique qu'à l'essai d'estimation.

Références : Newey & West (1987) Econometrica 55:703-708 ; Newey & West (1994) Rev. Econ. Stud. 61:631-653 ; Kiefer & Vogelsang (2005) Econometric Theory 21:1130-1164 ; Clopper & Pearson (1934) Biometrika 26:404-413 ; Ljung (1999) System Identification ; Åström & Hägglund (2006) Advanced PID Control.
