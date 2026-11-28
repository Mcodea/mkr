# Candidat arx 1.2.0 (F-ARX-3) — résultats sur graines neuves 4000–4199 : NON ADOPTÉ

Pré-enregistrement : addendum 2 de `protocole-critere-arx-automatique.md` (commit `b422189`, antérieur à la modification). Correctif : `candidat-arx-1.2.0.patch` (à appliquer sur `arx 1.1.0` ; le script `tests/reference/real_data/arx_estimation_burnin_study.py` en dépend). Données : `resultats-candidat-arx-1.2.0.json`. Populations synthétiques à vérité de structure connue, 200 cas par cellule.

## Principe testé
Le coût d'estimation de sortie ignore le transitoire d'amorçage (décroissance à 1 % du pôle dominant de l'estimation ARX de départ) : sans cela, l'estimateur déforme paramètres et retard pour réduire ce transitoire (cause établie sur 100 graines de développement : 8 refus sur 9 avec un retard faux, coût d'apprentissage du modèle estimé inférieur à celui du vrai).

## Résultats (limite fixe de 10 % de l'étendue)
| Population | σ | arx 1.1.0 | candidat 1.2.0 |
|---|---|---|---|
| P1 FOPDT (adéquat) | 0,01 / 0,04 / 0,10 | 96,5 / 99,0 / 99,0 % | 97,0 / 99,0 / 100 % |
| P2 SOPDT (adéquat) | 0,01 | 72,5 % | **85,5 %** |
| | 0,04 | 87,5 % | **96,0 %** |
| | 0,10 | 91,0 % | **94,0 %** |
| P3 Hammerstein (inadéquat) | 0,01 / 0,04 / 0,10 | 32,0 / 50,5 / 38,0 % | identique |
| P4 gain non invariant (inadéquat) | 0,01 / 0,04 / 0,10 | 0,0 / 0,0 / 1,5 % | identique |
S03 refusé aux quatre niveaux dans les deux versions.

## Verdict selon les critères fixés d'avance
(a) puissance : **satisfait** · (b) faux positifs de structure : **satisfait** (variation nulle) · (c) S03 : **satisfait** · **(d) tous les tests existants passent : NON satisfait** · (e) informatif : la proportion de P2 acceptés dont le retard estimé ne dépasse pas le vrai passe de 66 % à 57 % à σ = 0,04 (dénominateur plus grand : un SOPDT à seconde constante de temps rapide ressemble à un retard supplémentaire, ce n'est pas nécessairement une erreur ; la métrique est ambiguë).
**Le test qui échoue** : `test_arx_integrator_guard.test_true_first_order_is_still_published_and_close_to_the_truth`, graine 31 (un vrai premier ordre n'est plus accepté). Le candidat au bon retard (1,1,nk=3) passe la blancheur (lag-1 = 0,026) mais sa corrélation résidus/entrée (0,132) dépasse de peu la borne de Bonferroni à 99 % (≈ 0,123) ; en 1.1.0, une acceptation marginale par un candidat (2,2) masquait ce cas.

## Décision
**Non adopté** : le critère (d) était fixé d'avance et n'est pas satisfait ; je ne modifie pas le test pour le faire passer. `engine/arx.py` reste en **1.1.0**. Le candidat est conservé sous forme de correctif reproductible.
**Arbitrage proposé au client (non bloquant)** : les preuves sont favorables (+9 à +13 points de puissance sur SOPDT, aucun faux positif de structure en plus). Le test de la graine 31 est un test à graine fixe d'un événement de probabilité 1 % par candidat (huit graines : plusieurs pour cent de chance d'au moins un échec). Si le client juge qu'un tel test doit être remplacé par un critère statistique sur de nombreuses graines, la correction pourra être adoptée **par décision explicite et documentée**, jamais par un assouplissement silencieux. Variante techniquement plus propre à étudier ensuite : estimer l'état initial comme paramètre de nuisance (Ljung 1999, chap. 7) au lieu d'écarter le transitoire.
