# Résultats F42 — ARX en production (`arx 1.1.1`) sur les fichiers DaISy fournis (protocole `protocole-donnees-reelles-F42.md`, 2026-12-09)

**0 acceptation sur 12 décisions** (4 couples × 3 limites). Aucune modification du moteur, des ordres (ARX(1,1) et ARX(2,2)), des critères ni du découpage. Sorties : `donnees-recourse/f42.jsonl.gz`.

| Couple (apprentissage / validation) | Limite 5 % / 10 % / 20 % de l'étendue | Meilleur candidat (RMSE simulation libre en validation) | Motifs de refus du meilleur |
|---|---|---|---|
| exchanger col1→col2 (0–1999 / 2000–3999) | 0,34 / 0,68 / 1,35 | ARX(2,2), retard 1 : 0,703 | non blancheur (lag-1 = 0,37), résidus corrélés à l'entrée (0,69) ; à 5 % l'erreur dépasse aussi la limite |
| heating_system col1→col2 (0–399 / 400–800) | 4,4 / 8,8 / 17,5 | ARX(2,2), retard 4 : 3,49 (soit 4 % de l'étendue) | non blancheur (lag-1 = 0,996), corrélation à l'entrée (0,63) ; l'erreur passe la limite dès 5 % mais la porte rejette |
| cstr col1→col3 (T présumée) | 0,86 / 1,73 / 3,46 | ARX(2,2) : 0,241 | lag-1 = 0,97, corrélation 0,19 ; simulation divergente pour d'autres ordres |
| cstr col1→col2 (C_A présumée) | 0,0037 / 0,0075 / 0,015 | ARX(2,2) : 0,0022 | lag-1 = 0,985, corrélation 0,34 ; modèle instable pour d'autres ordres |

## Lecture
- Les erreurs de simulation libre sont parfois **faibles** (4 % de l'étendue pour `heating_system`, 3 % pour `cstr` col2) : un modèle linéaire d'ordre 2 suit la tendance. Mais la porte exige aussi des résidus blancs et non corrélés à l'entrée ; les résidus restent fortement structurés (lag-1 jusqu'à 0,996) : de la dynamique n'est pas modélisée (ordre > 2, non-linéarité du réacteur, dérive, ou perturbation non mesurée). La limite d'erreur seule aurait accepté `heating_system` à 10 % et 20 % : c'est la raison d'être de la porte, non un défaut.
- Je ne conclus pas que le procédé est « mal identifiable » : seules deux structures (ordre 1/1 et 2/2) sont explorées par le moteur actuel. Élargir les ordres, ajouter un bruit coloré (ARMAX/Box-Jenkins) ou une non-linéarité serait une **autre méthode**, à pré-enregistrer avec validation indépendante, pas un réglage des seuils actuels.
- `cstr` est une simulation présumée ; l'accord de la porte n'aurait pas été une preuve expérimentale. Provenance de tous les fichiers non vérifiée. Aucun lien avec le réglage PID n'est établi ici.
- Limite 3σ̂ (module non adopté), rapportée à titre d'information dans la sortie brute (ex. heating_system : 0,44 ; exchanger : 0,58) : encore plus stricte que les trois limites fixes.

**Bilan données réelles (F38–F42)** : toujours **0 acceptation**, par la voie échelons comme par la voie ARX bas ordre. Le cas d'acceptation reste à produire (essai physique ou enregistrement à paliers établis), ou à permettre par une méthode plus riche pré-enregistrée à part.
