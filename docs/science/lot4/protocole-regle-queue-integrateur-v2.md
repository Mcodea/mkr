# Protocole pré-enregistré — règle de queue de l'intégrateur, candidate R3 (W3, v2) — 2026-11-30, AVANT le code et AVANT l'exécution

Origine : l'étude v1 (`resultats-regle-queue-integrateur.md`) a établi que R1 est sûr mais n'admet que 50 % des intégrateurs avec inertie, la condition (b) « pentes égales » étant fausse pour une réponse qui **accélère** (la pente croît vers sa valeur finale k′A). Ce protocole ne reprend **aucune donnée** de v1 pour la validation : indices **8100–8199**. La règle ci-dessous est déduite de la forme des réponses, pas de l'ajustement d'un seuil aux résultats de v1.

## 1. Règle R3 (`tail_test.integrating_evidence(..., rule="no_slowdown")`)
Segment, moitiés, pentes, erreurs-types HAC de Newey-West et quantile à 99 % **identiques à R1**. Sortie à trois états :
- **`admissible`** : (a) pente finale significative dans le sens attendu (s₂ ≥ t·SE₂) **et** (b′) **aucun ralentissement démontré** : non (s₁ − q₁SE₁ > 0 et s₂ + q₂SE₂ < s₁ − q₁SE₁).
- **`incompatible`** : pente finale significative de signe opposé, **ou** ralentissement démontré (première pente significative et intervalle de la seconde entièrement en dessous).
- **`insufficient_data`** : sinon (pente finale non distinguable de zéro).
Justification : après le retard, la réponse d'un autorégulant (FOPDT, SOPDT) est à pente décroissante (concave au-delà de l'inflexion) ; celle d'un intégrateur pur est de pente constante ; celle d'un intégrateur avec inertie est à pente croissante vers une valeur finale (Åström & Hägglund 2006, ch. 2 ; Skogestad 2003). Un ralentissement démontré est donc incompatible avec les deux familles intégratrices ; une accélération ne l'est pas. **Limite déclarée** : un autorégulant lent encore dans sa phase initiale (inflexion d'un système d'ordre ≥ 2) accélère aussi : le risque correspondant est mesuré (T7).

## 2. Données (indices 8100–8199, 100 par cellule ; générateurs de `run_orientation.py`)
Procédés P1, P2, P3, P6, P1L, I1, I2 ; durée L ∈ {3, 5, 8} ; SNR ∈ {20, 50, 200} ; bruit blanc / AR(1) φ = 0,5 / φ = 0,9 ; perturbation ∈ {aucune, dérive 5 %, échelon de charge} ; mêmes définitions de vérité que v1 (intégrateur ; autorégulant établi à 5 % ; non établi ; confondu). Comparateurs : R0 (tolérance proposée), R1 (v1), R2.

## 3. Critères d'adoption (Clopper-Pearson 95 % ; comparaisons appariées par bootstrap 95 %)
- **T1′ fausse admission** (autorégulants établis, blanc, aucune perturbation, L ≥ 5, SNR ≥ 20) : borne supérieure ≤ 1 %.
- **T2′ détection, par famille** (I1 **et** I2 séparément, blanc, aucune perturbation, L ≥ 5, SNR ≥ 50) : borne inférieure ≥ 90 % pour **chacune**.
- **T3′ robustesse à la corrélation** (T1′ avec φ = 0,9) : borne supérieure ≤ 1 %.
- **T4′** détection R3 − R0 (intégrateurs, blanc, L ≥ 5, SNR ≥ 50) : borne inférieure ≥ −1 point.
- **T5′** fausses admissions R3 − R0 (autorégulants établis, aucune perturbation, tous bruits, L ≥ 5, SNR ≥ 20) : borne supérieure ≤ +1 point.
- **T7 autorégulants non établis** (risque de confusion avec un intégrateur) : admissions R3 − R0 (tous bruits, aucune perturbation, L ≥ 3) : borne supérieure ≤ +1 point.
- **T6 information** : trois états par cellule ; dérives et échelons de charge (confondus) ; R1, R2.
**Adoption** : R3 remplace R0 comme condition de refus dans `integrator.identify` (R0 conservé en avertissement) seulement si T1′–T5′ et T7 sont satisfaits. Sinon R0 est conservé et le résultat publié. Aucun seuil n'est modifié après lecture des résultats ; une troisième itération nécessiterait un nouveau protocole et de nouveaux indices.
