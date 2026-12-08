# Résultats F39 — TCLab réel, plusieurs échelons (Zenodo 24168803, CC BY 4.0, L. Angel 2026)

Protocole pré-enregistré : `protocole-donnees-reelles-F39.md` (commit antérieur au calcul). Banc : `tests/reference/real_data/evaluate_tclab_f39.py` ; sorties : `donnees-recourse/f39.jsonl.gz` (aucune donnée brute). MD5 de l'archive = MD5 officiel. `expA.csv` SHA-256 `14f8dbf9…de5` ; `expC.csv` SHA-256 `d163a57e…f69`.

## Résultat : **aucune acceptation** (0 / 20 paires évaluées, toutes familles refusées)
| Fichier | Entrée | Essais trouvés par `find_steps` | Paires | Acceptées |
|---|---|---|---|---|
| `expA.csv` | Q1 : 0 → 35 → 55 → 15 % (paliers de 900 s), Q2 = 0 | 3 (sens opposés possibles) | 3 | 0 |
| `expC.csv` | excitation multi-niveaux, 24 changements de Q1, Q2 = 0 | 7 (17 changements refusés : `baseline_too_short_or_unstable`) | 17 (Q2 constant dans toutes les fenêtres) | 0 |

Motifs de refus cumulés (4 familles × 20 paires) : `validation_rmse` 66, `validation_residuals` 66, `short_horizon` 34, `parameter_bound` 33, `fit_integrator_tail*` 14, `fast_pole_resolution` 3.

## Lecture (honnête, sans retouche)
1. **`expA` — critère dégénéré, non une inaptitude démontrée du procédé.** Les 10 échantillons de la ligne de base valent tous 28,311 °C (quantification du convertisseur, pas 0,032 °C) : écart-type nul, donc tolérance du PV = plancher d'arrondi (2,8·10⁻¹¹) et RMSE maximal exigé 1,4·10⁻¹¹ °C. Aucun modèle ne peut satisfaire un tel critère. **Limite identifiée d'ORIAS** : sur un capteur quantifié et un palier très court, le bruit « mesuré » est sous-estimé (le bruit de quantification d'écart-type ≈ q/√12 ≈ 0,009 °C est ignoré). Une correction fondée (plancher de bruit lié à la résolution) est **une hypothèse à documenter et à évaluer par un nouveau protocole sur données distinctes** ; elle n'a **pas** été introduite ici et ne doit pas l'être sur ces mêmes données.
2. **`expC` — essais trop courts.** Excitation changeante toutes les 100–300 s, plus rapide que la constante de temps du TCLab : réponses « non établies » (`response_not_settled`), `short_horizon`, bornes de paramètres. Cette excitation convient à une identification par prédiction d'erreur en continu, pas à la chaîne par échelons isolés : refus **justifié**.
3. `response_not_settled` apparaît aussi sur `expA` (paliers de 900 s) : la constante de temps du procédé n'est pas bien couverte par 900 s selon le critère du moteur.
4. Ce n'est ni une preuve d'incompatibilité du TCLab, ni une acceptation : **insuffisance de données conformes** (palier initial long avec bruit mesurable, échelons isolés et assez longs).

## Autres jeux examinés
- Zenodo 24286966 (Goubej et al., CC BY 4.0) : `experiment_siso_model_validation.csv` écarté avant calcul (résolution 0,49 °C, Q1 et Q2 simultanés).
- Zenodo 3534862 (TCLabSP, MIT) : essais à entrées aléatoires (archive 40 Mo), non adaptés aux échelons isolés ; non téléchargé.

## Suite possible (non engagée)
Un essai TCLab **ciblé** (palier initial ≥ 10 τ et ≥ 300 échantillons, deux échelons de sens opposés ≥ 6 τ, Q2 constant) répondrait aux exigences ; il relève du protocole de qualification physique. Une éventuelle correction « plancher de quantification » exige un protocole propre avec campagnes synthétiques quantifiées (non-régression) puis évaluation sur données réelles distinctes.
