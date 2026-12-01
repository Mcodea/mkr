# Résultats — variation et aptitude à la régulation estimées automatiquement (F9, protocole `protocole-aptitude-estimee-F9.md` + addendum 1) — 2026-12-01

Exécution du protocole figé (indices 24000–24099 ; P1, P2, P3, P5, P6 × SNR 20/50/200 × 100 ; 1 500 cas : **1407 analysables**, 145 sans critères de validation calculables, **93 plantages du banc** — voir l'erratum : `recommend_input` levée par des erreurs-types SOPDT à quatre clés, exception non interceptée dans cet exécuteur ; ces 93 cas (P2 : 76, P6 : 17) sont **absents** des mesures). Données : `donnees-recourse/f9-aptitude-estimee.jsonl.gz`.

## Verdict : méthode E NON adoptée (S1, voie « apte » : 0,8 %, borne supérieure 2,0 % > 1 %) — bénéfice très net, sécurité à confirmer
| Critère | Résultat | Seuil | |
|---|---|---|---|
| S1 inaptes de E, tous cas | 5/1164 = 0.4 % [0.1 ; 1.0] (D0 : 1/703 = 0.1 % [0.0 ; 0.8]) | borne sup. ≤ 1 % | satisfait |
| **S1 inaptes de E par la voie « apte »** | **4/501 = 0.8 % [0.2 ; 2.0]** (501 recommandations ; variation estimée médiane 3.4 %) | borne sup. ≤ 1 % | **non satisfait** |
| S2a couverture P2/P3/P6 à SNR 200 : E − D0 | +78.1 pt [+72.1 ; +83.6] (D0 48/219 = 21.9 % [16.6 ; 28.0] → E 219/219 = 100.0 % [98.3 ; 100.0]) | borne inf. ≥ +20 pt | satisfait |
| S2b couverture P5 faible : E − D0 | +92.3 pt [+85.7 ; +96.7] (D0 0/91 = 0.0 % [0.0 ; 4.0] → E 84/91 = 92.3 % [84.8 ; 96.9]) | borne inf. ≥ +20 pt | satisfait |
| S3 non-régression P1 : couverture ; inaptes | +2.6 pt [+1.1 ; +4.5] ; inaptes +0.0 pt | ≥ −1 pt ; ≤ +0,5 pt | satisfait |
Information : temps de réponse E/D0 (cas communs) : médiane 1.00 ; états des familles : {'compatible': 1068, 'insufficient_data': 1289, 'fit_for_control': 785, 'unfit': 210}.

## Lecture
1. **La méthode lève presque tous les refus injustifiés sans aucune saisie** : procédés d'ordre supérieur à SNR 200 : 22 % → 100 % ; non-linéarités faibles : 0 % → 92 % ; procédé linéaire : 97 % → 100 %. La variation estimée médiane est de 3,4 % : l'erreur de modèle mesurée sur l'essai indépendant est faible.
2. **Les 4 réglages inaptes de la voie « apte » sont tous des P5 à κ négatif (−0,26 à −0,49)** : linéarisés au point de fonctionnement ils sont stables avec une excellente marge (Ms 1,0–1,1) mais la boucle **non linéaire** ne revient pas à ±10 % de la consigne dans l'horizon : le gain incrémental K(1 + 2κ) est quasi nul, la boucle est extrêmement lente. L'erreur mesurée sur **un** essai de validation (ν̂ de 0,29 à 0,5) ne borne pas la variation de gain **entre points de fonctionnement**. 
3. Piste (protocole F9b) : estimer en plus la **variation entre les deux essais indépendants** (paramètres ajustés séparément sur chaque essai : gain et constante de temps), qui révèle une dépendance au point de fonctionnement, et vérifier en même temps la sécurité de la chaîne par défaut sur les recommandations SOPDT (banc corrigé).
## Limites
Synthétique ; bruit blanc ; 93 cas absents (défaut du banc) ; une seule non-linéarité ; aucune donnée réelle.
