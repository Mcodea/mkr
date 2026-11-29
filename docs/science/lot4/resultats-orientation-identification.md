# Résultats — orientation avant l'identification (2026-11-29)

Protocole figé : `protocole-orientation-identification.md` (v1.0 + addenda 1 et 2, tous **antérieurs** à l'exécution). Module : `engine/trial_orientation.py` 1.0.0 (contrat IPC révision 10, opération `orient_trial`), 10 tests. **Données synthétiques** (E1 : 19 600 cas ; E2 : 3 000 cas ; aucun plantage), aucun jeu réel d'échelon net disponible. Ni validation expérimentale ni qualification industrielle.

## Constat sur la règle précédente (classification v1, pente non significative = « autorégulant »)
Sur les 7 722 cas dangereux (vérité intégrateur, ou autorégulant pas encore établi à 5 % près), **v1 déclare « autorégulant » à tort 1 935 fois (25,1 %, IC [24,1 ; 26,0])** : SNR 2 : 1 008/1 098 ; SNR 5 : 627/1 113 ; SNR 10 : 242/1 104 ; SNR 20 : 58/1 092. Le défaut signalé par le responsable est réel et massif : un bruit fort rend toute pente « non significative ». **La règle v1 est retirée de l'application** (le code reste dans `response_class.py`, marqué retiré).

## E1 — dynamique v2 (preuve positive d'établissement)
| Critère | Résultat | Seuil | Verdict |
|---|---|---|---|
| D1 fausse autorégulation (intégrateur ou non établi classé « autorégulant ») | **0 / 7 722**, borne sup. 0,048 % | ≤ 1 % | satisfait |
| D2 faux intégrateur (autorégulants, L ≥ 5) | 21 / 7 000 = 0,30 %, borne sup. 0,46 % | ≤ 1 % | satisfait |
| D3 intégrateurs reconnus (L ≥ 5, SNR ≥ 50) | 1 115 / 1 200 = 92,9 %, borne inf. 91,3 % | ≥ 90 % | satisfait |
| D4 plateaux établis reconnus (L ≥ 8, SNR ≥ 200) | v2 100 % contre v1 87,6 % ; différence +12,4 pts, IC [10,3 ; 14,5] | borne inf. ≥ 0 | satisfait |
**Adoptée** : la règle v2 remplace v1. D5 (information) : plateaux établis reconnus à L ≥ 8 — SNR 50 : v1 99,2 % mais v2 **63,8 %** ; SNR 200 : 98,8 % → 100 % ; SNR 1 000 : 76,4 % → 100 %. **Le prix de la preuve positive est publié** : à SNR 50 un tiers des plateaux établis restent « indéterminés » (la preuve d'une dérive ≤ 2 % de la réponse demande R ≳ 55 σ, dérivé analytiquement dans l'addendum 2) ; à SNR ≤ 20 aucun n'est reconnu, par construction. Causes d'« indéterminé » : bruit trop fort pour prouver l'établissement 8 981, pente non constante/pas établie 3 397, ligne de base non stationnaire 136, réponse non significative 1.
Intégrateurs : « indéterminé » à SNR ≤ 5 (la pente est noyée) ; à SNR 1 000 jusqu'à 12 % car deux pentes quasi identiques deviennent significativement différentes (courbure du retard du second ordre) : conservateur, jamais classés « autorégulant ».

## E2 — mode d'acquisition (indépendant de la dynamique)
| Critère | Résultat | Seuil | Verdict |
|---|---|---|---|
| A1 faux « boucle fermée possible » sur essais ouverts (commande constante) | 0 / 600, borne sup. 0,61 % | ≤ 1 % | satisfait |
| A2 boucle fermée reconnue (commande qui varie) | 600 / 600, borne inf. 99,4 % (chaque famille 100 / 100) | ≥ 95 % | satisfait |
| A3 mode déclaré (colonne MANUAL) | 600/600 manuel→ouverte, 600/600 automatique→fermée | 100 % | satisfait |
| A4 boucle fermée à commande **saturée** prise pour « boucle ouverte probable » | **212 / 400 = 53 %** | information | **limite déclarée** : indiscernable d'un essai ouvert sans mode déclaré |
Réglage de boucle fermée volontairement prudent, sur le modèle exact : cas favorable ; non évalué : régulateurs agressifs, perturbations, commande bruitée en boucle ouverte, échantillonnage irrégulier. En boucle fermée la dynamique du procédé est **toujours déclarée indéterminée** (l'action intégrale ramène la mesure à la consigne).

## Décision
Adoptée : (i) mode d'acquisition avec niveau de preuve explicite (déclaré / probable / possible) ; (ii) dynamique à preuve positive ; (iii) adéquation des données (excitation, réponse/bruit, échantillons, temps mort apparent, stationnarité) ; (iv) familles plausibles **sans imposer** (indéterminé → essai complémentaire ; pente constante → Intégrateur **et** FOPDT). Prochaines étapes : affichage avant l'identification dans l'écran d'identification (capture à lire) ; comparaison automatique des familles plausibles par aptitude à la régulation (protocole distinct).
Reproduction : `run_orientation.py --exp E1|E2`, `analyze_orientation.py`, `engine/test_trial_orientation.py`, données `donnees-recourse/orientation-*`.
