# Protocole F36b-2 / F36c — confirmation sur données indépendantes (pré-enregistré avant tout calcul sur ces indices)

Suite de `protocole-correction-incertitude-F36b.md` (§4) après la lecture des résultats de développement F36b-1 (`resultats-developpement-correction-incertitude-F36b1.md`). **Aucun résultat de ces indices n'est connu.** Code : banc `run_f36b_common.py` **inchangé** (même commit épinglé que F36b-1 pour le cœur ; seuls les fichiers `run_f36b{c,d}.py`/`run_f36c{a,b}.py` fixent les indices), analyse `analyze_f36b.py` inchangée.

## 1. Décisions déjà prises par la règle figée de F36b (sans nouvelle liberté)
- **K-A** ne satisfait pas R sur le développement (1 perte majeure Ms > 2,5 en performance, AR(1)) : écarté.
- **K-B** : D2 (association τ₂≈τ × retard sous-estimé) n'est **pas** significative (Fisher p = 0,35 et 0,12) : **abandonné par la règle de F36b**, dans le cadre de l'hypothèse « non-identifiabilité de la borne ». Constat conservé : le mécanisme « borne ⇒ sous-estimation » est **non démontré** (réfuté dans ces données : la borne est le cas courant, 65 % des SOPDT).
- **K-C** satisfait S, R, P sur les deux jeux de développement ⇒ **sélectionné** par la règle figée.

## 2. F36b-2 : confirmation de K-C
Indices neufs : bruit blanc `START 98000`, AR(1) 0,9 `START 99000`, `COUNT 444` chacun (11 988 cas ; mêmes strates P2/P3/P6 × SNR 20/50/200 × L 3/5/8). Critères S (bloquant), R, P, C (information), N du protocole F36b §2, appliqués au **bras C** ; les autres bras sont calculés mais **non éligibles** sur ces indices.

## 3. F36c : candidat K-B reformulé, sur données encore distinctes
Motivation nouvelle (ce n'est **pas** la justification de F36b) : D1 montre que l'intervalle de retard publié (`[retard, retard + instant de début]`) ne couvre le vrai retard que dans 46 % (blanc) et 32 % (AR(1)) des SOPDT/P2, alors que l'intervalle de vraisemblance de profil (seuil F 95 %, inflation AR(1) K1) le couvre dans 89 % et 96 % ; sur le développement, K-B n'a produit aucun instable ni inapte en AR(1) en ne retirant presque aucune recommandation sûre. Résultat de développement **non confirmé** : F36c le met à l'épreuve.
Indices neufs : blanc `START 100000`, AR(1) `START 101000`, `COUNT 444`. Même banc, mêmes critères S/R/P/C/N sur le **bras B**. Tout autre bras est non éligible.
Précision : D1 n'est interprétable (vrai retard = retard nominal du procédé) que pour SOPDT/P2 ; pour P3 (chaîne de retards) et P6 (réponse inverse) le « retard » équivalent d'un modèle SOPDT/FOPDT n'est pas le paramètre `theta` du générateur ; les taux de couverture de ces strates sont publiés mais non interprétés.

## 4. Règle de décision finale (figée)
1. Si B satisfait S, R, P, N sur F36c ⇒ B est adopté (même sécurité, moins d'abstentions : perte de recommandations sûres ≤ celle de C) ; K-C n'est alors pas intégré.
2. Sinon, si C satisfait S, R, P, N sur F36b-2 ⇒ C est adopté (réserve : refus `uncertainty_not_estimable` sur les SOPDT à covariance non estimable, publiés comme **absence de preuve**, pas comme incompatibilité).
3. Sinon, aucune intégration ; instruction des échecs et F36d.
Dans tous les cas : une seule instabilité parmi les réglages recommandés du bras éligible ⇒ ce bras est écarté (critère S bloquant). L'intégration au moteur (code, tests, textes de motifs sans modification de l'interface), puis les campagnes N sur le code épinglé, suivent et feront l'objet de leurs propres résultats.
