# Résultats F36b-1 — développement des corrections de l'incertitude de réglage

Protocole : `protocole-correction-incertitude-F36b.md` (commit 2e46d5d, antérieur au code). Banc `run_f36b_common.py`, analyse `analyze_f36b.py`, code épinglé 4e56d12, run GitHub Actions 47663876669. Données : `donnees-recourse/f36b{a,b}.jsonl.gz` ; chiffres : `resultats-developpement-correction-incertitude-F36b1-f36b{a,b}.json` ; preuves : `campagnes/preuves/f36b*`. **Données de développement : aucune adoption sur ces indices.** Synthétique uniquement.

## Intégrité
5 994 / 5 994 cas par campagne, 0 manquant, 0 doublon, 0 contradictoire, 0 plantage, 16 provenances conformes, code et arbre `engine` épinglés, politiques 1.3.0 (Bartlett, K1), contrôle de graine (vide) réussi. Recalcul de contrôle : 10 clés tirées au hasard par campagne, recalculées localement avec `--keys` : **0 écart** (discret exact, flottants 1e-6) sur les 20 cas (`campagnes/preuves/f36b*-recalcul-*`).

## Cas analysables
Blanc (96000) : 3 636 analysables (1 876 abstentions, 482 refus d'essai) ; AR(1) (97000) : 2 375 (3 573 abstentions, 46 refus d'essai). L'abstention très élevée en AR(1) est le comportement connu de la porte (F35), non modifié.

## Résultat de la chaîne actuelle (BASE) — **défavorable, publié**
AR(1) : parmi les réglages recommandés, **instables : 0 (robuste), 3 (équilibré), 5 (performance)** ; inaptes 6 / 9 / 16 ; pertes majeures ou instables 4 / 8 / 10 sur ≈ 2 320 recommandés. Blanc : 0 instable, inaptes 0 / 0 / 7 (tous FOPDT sur P6, performance). Le critère S bloquant n'est donc **pas** satisfait par la chaîne actuelle en AR(1) : confirmation de F35 sur des indices neufs.

## Bras candidats (recommandés / instables / inaptes / pertes majeures ou instables / réglages sûrs de BASE perdus ; par objectif robuste | équilibré | performance)
Bruit blanc :
| Bras | robuste | équilibré | performance |
|---|---|---|---|
| BASE | 3634 / 0 / 0 / 0 / 0 sur 3634 | 3634 / 0 / 0 / 0 / 0 sur 3634 | 3634 / 0 / 7 / 0 / 0 sur 3627 |
| A | 3631 / 0 / 0 / 0 / 3 sur 3634 | 3631 / 0 / 0 / 0 / 3 sur 3634 | 3631 / 0 / 0 / 0 / 3 sur 3627 |
| B | 3634 / 0 / 0 / 0 / 0 sur 3634 | 3634 / 0 / 0 / 0 / 0 sur 3634 | 3634 / 0 / 3 / 0 / 0 sur 3627 |
| C | 2913 / 0 / 0 / 0 / 721 sur 3634 | 2913 / 0 / 0 / 0 / 721 sur 3634 | 2913 / 0 / 0 / 0 / 721 sur 3627 |
| AB | 3631 / 0 / 0 / 0 / 3 sur 3634 | 3631 / 0 / 0 / 0 / 3 sur 3634 | 3631 / 0 / 0 / 0 / 3 sur 3627 |
| AC | 2912 / 0 / 0 / 0 / 722 sur 3634 | 2913 / 0 / 0 / 0 / 721 sur 3634 | 2913 / 0 / 0 / 0 / 721 sur 3627 |

AR(1) 0,9 :
| Bras | robuste | équilibré | performance |
|---|---|---|---|
| BASE | 2321 / 0 / 6 / 4 / 0 sur 2315 | 2321 / 3 / 9 / 8 / 0 sur 2312 | 2321 / 5 / 16 / 10 / 0 sur 2305 |
| A | 2285 / 0 / 0 / 0 / 35 sur 2315 | 2287 / 0 / 1 / 0 / 33 sur 2312 | 2289 / 0 / 1 / 1 / 30 sur 2305 |
| B | 2319 / 0 / 0 / 0 / 1 sur 2315 | 2321 / 0 / 0 / 0 / 0 sur 2312 | 2321 / 0 / 0 / 0 / 0 sur 2305 |
| C | 1817 / 0 / 0 / 0 / 501 sur 2315 | 1817 / 0 / 0 / 0 / 498 sur 2312 | 1817 / 0 / 0 / 0 / 492 sur 2305 |
| AB | 2284 / 0 / 0 / 0 / 36 sur 2315 | 2285 / 0 / 0 / 0 / 34 sur 2312 | 2288 / 0 / 0 / 0 / 30 sur 2305 |
| AC | 1807 / 0 / 0 / 0 / 511 sur 2315 | 1807 / 0 / 0 / 0 / 508 sur 2312 | 1808 / 0 / 0 / 0 / 501 sur 2305 |

## Diagnostics pré-enregistrés
- **D1** (couverture du vrai retard) : SOPDT/P2 — intervalle publié `[retard, retard+début]` : 46,0 % (blanc), 31,9 % (AR(1)) ; intervalle de profil : 88,6 % et 95,7 %. H1 (couverture ≪ 95 %) confirmée pour l'intervalle publié. Pour P3/P6 et pour FOPDT sur P2 (modèle d'ordre inférieur) le retard du modèle n'est pas le `theta` du générateur : couverture 0–36 %, **non interprétable** (publiée dans les JSON).
- **D2** (τ₂≈τ × retard sous-estimé < 0,7 × vrai × inapte) : Fisher p = 0,35 (blanc), 0,12 (AR(1)) pour la sous-estimation ; p = 1,0 pour l'ineptie ⇒ **pas d'association** ; la borne est le cas courant (716/1 103 et 466/710 SOPDT). Hypothèse de F36a (7/10) **non confirmée** ; K-B est abandonné par la règle figée.
- **D3** (A) : parmi les cas inaptes de BASE en AR(1), A en refuse 2/16 et en laisse 1 inapte.

## Application de la règle de sélection figée
- K-A : S satisfait ; R : **1 perte majeure (Ms > 2,5) en performance, AR(1)** (critère « perte majeure : 0 ») ⇒ non satisfait.
- K-B : abandonné (D2).
- **K-C** : S satisfait (0 instable), R satisfait (0 inapte, 0 perte majeure, deux jeux), P : réglages sûrs de BASE perdus 19,8–19,9 % (blanc) et 21,3–21,6 % (AR(1)) ≤ 25 % ⇒ **retenu pour F36b-2**.

## Réserves sur K-C (publiées)
- La perte est quasi entièrement le refus `uncertainty_not_estimable` (covariance mal conditionnée) : 715 (blanc) et 443 (AR(1)) cas, tous des SOPDT à ajustement sur la borne ; 380/1 101 (blanc) et 168/672 (AR(1)) des SOPDT recommandés par BASE sont conservés. C'est une **absence de preuve** (l'incertitude n'est pas estimable), pas une incompatibilité démontrée ; la part sûre refusée est élevée.
- En bruit blanc, C ne refuse aucun des 7 cas inaptes de BASE (FOPDT/P6) : il les corrige par une boîte plus large (réglage moins agressif) ; en AR(1), C refuse 12/16 et corrige les 4 autres.
- Coût de performance : temps de réponse médian C/BASE ×1,00 (blanc), ×1,25 (AR(1)) sur les cas conservés (p90 ×1,25).
- Le bras B (profil) donne en AR(1) 0 instable et 0 inapte en ne retirant presque aucune recommandation sûre ; il est **écarté seulement par la règle D2**, dont la prémisse (borne ⇒ sous-estimation) est réfutée : sa justification est reformulée sur D1 et mise à l'épreuve sur données distinctes (F36c, `protocole-confirmation-F36b2-F36c.md`, pré-enregistré avant tout calcul sur les indices 98000–101999).

## Limites
Synthétique, bruits blanc et AR(1) 0,9 ; trois familles de procédés ; aucune donnée physique ; développement : aucune qualification. Les critères de la chaîne intégrée (N) ne sont pas évalués ici.
