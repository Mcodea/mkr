# Protocole pré-enregistré — chaîne de production sur procédés intégrateurs : bruit coloré et SNR 200 (F25) — v1.0, 2026-12-04, AVANT le banc

## Motif
F21 a confirmé D1 (jugement sur l'ensemble de modèles) sur I1/I2 pour SNR 20/50, essais de 2 à 8 constantes de temps, **bruit blanc**. Les limites déclarées : bruit coloré, SNR ≥ 200. Les bruits de mesure industriels sont rarement blancs (filtrage, perturbations lentes) ; le protocole étend la confirmation à un bruit AR(1) de coefficient 0,9 (même générateur que F3/F10 : `run_factorial3.NOISES`), où la variance des estimateurs est sous-estimée par une hypothèse de bruit blanc (politique adoptée `coloredNoise = effective_dof`, W9).

## Plan
Banc `run_f25.py` = `run_f19.py` (chaîne de production inchangée) avec **bruit AR(1) φ = 0,9** (`run_factorial3.build(..., "ar09", ...)`, σ calibré sur le SNR) ; plantes I1, I2 ; SNR **{20, 50, 200}** ; L **{2, 3, 5, 8}** ; indices **87000–87199** (4 800 cas, disjoints de toute étude précédente) ; politiques adoptées enregistrées ; infrastructure de campagnes (16 lots, code épinglé, vérification avant analyse). Bras P0 = profil seul (référence) ; P1 = production. Vérité : `truth3.inept`.

## Critères (figés ; Clopper–Pearson bilatéral 95 % ; analyseur `analyze_f19.py` inchangé, + ventilation par SNR dans le JSON)
- **R1** : inaptes parmi les recommandations robustes de P1 : borne supérieure ≤ 1 %, effectif ≥ 367 sans inapte.
- **R2** : cas où P1 est inapte alors que P0 ne l'est pas : 0 attendu ; tout cas publié.
- **R3 (information)** : refus ajoutés, réglages indicatifs, strates (SNR, L, famille).
**Décisions préalables.** R1 et R2 satisfaits ⇒ D1 confirmé en bruit AR(1) 0,9 (synthétique). Sinon : analyse du mécanisme (hypothèse a priori : sous-estimation de l'incertitude par la corrélation du bruit, cohérente avec la politique W9), correction **justifiée par une référence** (degrés de liberté effectifs, Bartlett 1946 ; Box–Jenkins), nouveau protocole sur indices neufs ; aucun seuil modifié.

## Limites
Synthétique ; AR(1) 0,9 seulement (pas de bruit non gaussien, de dérive lente ni de perturbation de charge) ; I1/I2 ; ≠ qualification industrielle.
