# Protocole pré-enregistré — validité de la réduction de modèle (règle de la moitié) du réglage de l'intégrateur avec inertie — v1.0, 2026-12-01, AVANT le code et AVANT l'exécution

Origine : directive du 2026-11-30, point 1 (« étudier la réduction de modèle scientifiquement justifiée »). `recommend_ipdt.simc` applique, d'après Skogestad (2003, J. Process Control 13:291-309), la **règle de la moitié** : si τ ≤ θ (θ = retard effectif), l'inertie est absorbée dans le retard (θ′ = θ + τ/2, intégrateur pur) et un **PI** suffit ; si τ > θ, **PID** à τ_D = τ (forme série). La robustesse est toujours jugée sur le modèle complet ; la réduction ne change donc que la **formule du régulateur**. On vérifie numériquement que ce choix de structure n'est dominé par aucune alternative.
## Plan (déterministe, sans bruit : le modèle est exact ; θ = 1 s, période d'échantillonnage h = 0,1 s, retard effectif θ + h/2)
Grille τ/θ ∈ {0,05 ; 0,1 ; 0,2 ; 0,5 ; 1 ; 2 ; 5 ; 10 ; 20}, gain K = 1. Trois structures calculées sur le **même** modèle complet K e^{−θs}/(s(τs + 1)) :
- **A (règle actuelle)** : réduction + PI si τ ≤ θ, PID série sinon ;
- **B (toujours PID)** : PID série à τ_D = τ pour tout τ ;
- **C (toujours réduit)** : PI de la règle de la moitié pour tout τ.
Pour chaque structure, le temps de réponse **le plus rapide** (grille `MULTIPLES` de `recommend`, multiples du retard effectif) dont la boucle échantillonnée est **exactement stable** (valeurs propres, deux schémas d'intégrale) **et** de sensibilité maximale échantillonnée ≤ 1,7 (objectif « balanced ») est retenu. Mesures sur la boucle nominale : IAE d'une perturbation de charge unitaire à l'entrée, IAE d'un échelon de consigne, gain de bruit vers la commande (`noise_to_control_gain`), dépassement.
## Critère (figé, sans seuil numérique)
La structure A est **conservée** si, pour chaque τ/θ de la grille, **aucune des deux alternatives ne la domine strictement** : une alternative domine strictement A si elle a à la fois une IAE de charge **inférieure** et un gain de bruit **inférieur ou égal** (à Ms ≤ 1,7 atteint). Si une domination existe, la zone concernée est publiée et la règle est réévaluée par un protocole distinct. Information : rapports d'IAE et de gain de bruit de B et C à A, par τ/θ.
## Limites
Modèle exact (pas d'incertitude d'identification) ; pas de saturation ; le critère mesure la dominance sur deux grandeurs seulement ; aucune donnée réelle.
