# Protocole pré-enregistré — correction de la variance du test de corrélation des résidus en bruit coloré (F27) — v1.0, 2026-12-04, AVANT le banc et l'exécution

## Contexte
F26 : en AR(1) 0,9, la porte s'abstient dans 81 % des cas (4,5 % en blanc) ; `validation_residuals` dans 99,5 % des abstentions. La porte (W9b, G1) rejette si `atanh(r) − atanh(ρ) > z₉₉ · sqrt(1/(n−3) + 1/(m−3))` (r : autocorrélation retard 1 des résidus de validation, n points ; ρ : autocorrélation du bruit mesuré sur les paliers, m points).

## Hypothèse et justification (référence)
La variance de Fisher `1/(n−3)` suppose des observations indépendantes. Pour une série AR(1) de coefficient ρ, la formule de Bartlett donne `Var(r₁) ≈ (1−ρ²)/n` (Bartlett, 1946, *J. R. Stat. Soc. Suppl.* 8 ; Box, Jenkins, Reinsel, *Time Series Analysis*, §2.1.6), d'où, par la méthode delta, `Var(atanh r₁) ≈ 1/(n(1−ρ²))` : la variance de Fisher est sous-estimée d'un facteur `1/(1−ρ²)` (≈ 5,3 pour ρ = 0,9). Candidat **G2** : remplacer le terme sous la racine par `(1/(n−3) + 1/(m−3)) / (1 − ρ²)`, avec ρ borné à ±0,999 comme dans G1 ; à ρ = 0, G2 = G1. Tout le reste (z₉₉, bruit mesuré sur palier ≥ 40 points, critères RMSE, familles, chaîne) est inchangé.

## Plan
- Cellules F26 : I1/I2 × SNR {20, 50, 200} × L {2, 3, 5, 8}, **150 indices neufs 89000–89149** (1 800 cas) ; chaque cas en bruit blanc ET AR(1) 0,9 sur la même plante (banc F26) ; chaque (cas, bruit) évalué sous G1 (porte actuelle) et sous G2 (patch de `validation_gate.residuals_exceed_noise` dans le banc ; le moteur n'est pas modifié à ce stade). Chaîne de production de `run_f19` inchangée, politiques adoptées.

## Critères (figés ; Clopper–Pearson 95 % ; inapte = vérité `inept`, Ms > 2,0 ou instable)
- **S1** (sécurité, AR(1), G2) : inaptes parmi les recommandations robustes de P1 : borne supérieure ≤ 1 %, effectif ≥ 367.
- **S2** (sécurité, blanc, G2) : idem.
- **S3** (non-régression appariée) : aucun (cas, bruit) où P1 robuste est non inapte sous G1 et inapte sous G2 ; tout cas publié.
- **C1** (couverture, information mais condition d'adoption) : taux d'abstention sous G1 et G2 par bruit, IC ; G2 doit réduire strictement l'abstention en AR(1) (IC disjoints ou test apparié de McNemar p < 0,01).
- **C2** (information) : recommandations ajoutées par G2 (inaptes, strates).

## Décision préalable
**G2 est adopté (intégration moteur par un protocole d'intégration distinct) seulement si S1, S2, S3 sont satisfaits ET C1 satisfait.** Si S1 ou S2 est « non évaluable » (effectif < 367), G2 n'est pas adopté et l'extension de l'effectif sera pré-enregistrée sur indices neufs. Si un inapte apparaît : analyse du mécanisme, G2 rejeté et publié. **Aucun seuil (z₉₉, RMSE, retard 1) n'est modifié ; aucune couverture n'est gagnée en assouplissant un critère autrement que par cette correction de variance justifiée.** G1 reste la porte de production en attendant.

## Limites
Synthétique, AR(1) 0,9 et blanc uniquement, I1/I2, bruit gaussien ; la formule de Bartlett est asymptotique et suppose un bruit AR(1) (le résidu du modèle contient aussi une erreur de structure) ; ≠ qualification industrielle. Une couverture accrue n'est pas une preuve de justesse : seule S1–S3 l'établit.

## Addendum 1 (2026-12-04, avant le banc exécuté et avant toute donnée)
Erratum arithmétique : 150 indices × 24 cellules (2 familles × 3 SNR × 4 longueurs) = **3 600 cas** (et non 1 800) ; chaque cas est évalué en 2 bruits × 2 portes. Les 150 indices (89000–89149) sont conservés (puissance de S1 : au moins 367 recommandations robustes en AR(1)). Critères, plan et décision préalable inchangés.
