# Protocole pré-enregistré — boucle fermée : test de reproductibilité des deux fenêtres indépendantes (F7) — v1.0, 2026-12-01, AVANT le code et AVANT l'exécution

Origine : F6 (`resultats-boucle-fermee-F6.md`) : la dispersion publiée par `closed_loop.identify` est sous-évaluée (vérité dans ± 2 dispersions : 66–75 %) ; les erreurs ont des **queues lourdes** (quantile 95 % de |erreur|/dispersion : K 6,3 ; τ 5,4 ; θ 4,7, médianes ≈ 1) : quelques estimations sont très erronées sans que la dispersion l'annonce. La voie estime **déjà** les paramètres sur deux fenêtres **indépendantes** (estimation, validation) mais fond leur écart dans la dispersion (`max(bootstrap, |écart|/√2)`) au lieu de le **tester**.
## Règle candidate G (test de reproductibilité)
Soit p̂ l'estimation de la fenêtre d'estimation, p̂′ celle de la fenêtre de validation, s_b la dispersion de bootstrap par blocs (étape 2) de la fenêtre d'estimation. Le modèle est **refusé** (`windows_disagree`) si pour l'un des trois paramètres (K, τ, θ) : |p̂ − p̂′| > z₀,₉₉₅ · √2 · s_b, avec z₀,₉₉₅ = 2,576 (deux réplicats indépendants du même procédé doivent concorder à la dispersion de bootstrap près, niveau 99 %). Aucune autre règle de la voie ne change ; le champ additif `bootstrapSpread` publie s_b.
## Données (indices 23000–23149, protocole F6 inchangé : P1, P2, P3, P6 × SNR 20/50/200 × 150 tirages = 1 800 cas)
Mêmes générateurs, régulateur, perturbation et réglage guidé que F6. Bras : **A** (voie actuelle : `assessment.accepted`) ; **G** (A et test de reproductibilité).
## Critères (figés ; Clopper-Pearson 95 % ; différences appariées par bootstrap 95 %)
- **G1 calibration (P1, modèles acceptés par G)** : pour chacun des trois paramètres, part des cas dont la vérité est dans [estimation ± 2 × dispersion publiée] : borne inférieure ≥ 90 %.
- **G2 sécurité** : inaptes parmi les réglages issus de modèles acceptés par G : borne supérieure ≤ 1 %.
- **G3 utilité** : taux d'acceptation de G ≥ 10 % de l'ensemble des cas (la règle ne doit pas rendre la voie inutilisable) et information : acceptation par SNR.
**Décision** : si G1–G3 sont satisfaits, G est adoptée (réponse `windows_disagree` dans `assessment.reasons`) ; l'étiquette « expérimentale » est conservée dans tous les cas. Sinon rien n'est modifié et le résultat est publié ; une autre approche (méthode à erreur de prédiction / variable instrumentale) serait alors l'objet d'un protocole distinct.
## Limites
Celles de F6 (synthétique, PI favorable, perturbation AR(1) unique, pas de saturation, aucune donnée réelle).
