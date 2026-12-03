# Protocole pré-enregistré — confirmation de l'implémentation moteur du jugement sur l'ensemble de modèles (F21) — v1.0, 2026-12-03, AVANT l'exécution

## Motif
F20 a évalué D1 dans un banc (`run_f20.py`) : 0/2 737 inaptes [0 ; 0,135 %] contre 35/2 738 pour D0. D1 est désormais **dans le moteur** (`integrator` 1.4.0 publie `structure`, `recommend` 1.3.0 juge sur l'ensemble de modèles ; test d'équivalence déterministe sur 4 cas fixes). Une implémentation ≠ le banc qui l'a évaluée : ce protocole confirme sur des **données neuves** que la chaîne de production **réelle** (aucun code de banc pour D1) tient le critère de sécurité.

## Plan
Banc `run_f21.py` = `run_f19.py` (inchangé : chaîne de production appelant `family_comparison`, `fitness.assess`, `fitness.guided_payload`, `recommend.calculate`, donc `structure` publiée par `integrator.identify`) sur les cellules de F19/F20 (I1, I2 × SNR {20, 50} × L {2, 3, 5, 8}, bruit blanc), indices **84000–84199** (3 200 cas ; disjoints de tous les précédents), politiques adoptées enregistrées, reprise JSONL. Bras P0 = réglage avec erreurs-types de profil seules (référence appariée, sans variation estimée ni structure), P1 = production.

## Critères (figés ; Clopper-Pearson bilatéral 95 % ; analyseur `analyze_f19.py` inchangé)
- **R1** : inaptes (Ms vrai > 2,0) parmi les réglages robustes de P1 (familles intégrantes) : borne supérieure ≤ 1 % ; effectif minimal 367 sans inapte.
- **R2** : cas où P1 est inapte alors que P0 ne l'est pas : 0 attendu ; tout cas publié.
- **R3 (information)** : refus ajoutés, réglages indicatifs, rapport des constantes de temps P1/P0 ; **R4** strates.
**Décision préalable** : R1 et R2 satisfaits ⇒ D1 **confirmé** sur ces cellules (synthétique), pas qualifié industriellement. R1 ou R2 non satisfait ⇒ défaut d'implémentation ou de généralisation : analyse des cas, correction justifiée, nouveau protocole ; D1 reste actif (jamais moins sûr que D0 d'après F20) mais publié comme non confirmé. Aucun seuil modifié.

## Limites
Synthétique, bruit blanc, I1/I2 ; cellules SNR 20/50 uniquement (SNR ≥ 200 non couvert : F18 à F19 n'y ont pas relevé d'inapte mais ce n'est pas une confirmation de D1 hors cellules) ; ≠ qualification industrielle.
