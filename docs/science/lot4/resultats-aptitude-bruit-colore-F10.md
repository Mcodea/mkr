# Résultats — aptitude estimée sous bruit coloré AR(1) (F10, protocole `protocole-aptitude-bruit-colore-F10.md` + addendum 1) — 2026-12-02

Exécution complète (1 000 cas, indices 28000–28049 ; 0 plantage, 0 doublon, 42 cas sans critères calculables, 958 analysables). Données : `donnees-recourse/f10-aptitude-bruit-colore.jsonl.gz`.

## Verdict (critères figés) : E2 CONFIRMÉ sous bruit AR(1) dans ce montage — avec une réserve de portée majeure
| Critère | Résultat | Seuil | |
|---|---|---|---|
| S1 inaptes de E2, tous cas | 0/837 [0 ; 0,44 %] | borne sup. ≤ 1 % | satisfait |
| S1 inaptes de E2, voie « apte » | 0/837 [0 ; 0,44 %] | borne sup. ≤ 1 % | satisfait |
| S2 couverture E2 − D0 | +87,4 pt [+85,2 ; +89,5] | borne inf. ≥ −1 pt | satisfait |
| S2 inaptes E2 − D0 | 0 [0 ; 0] | borne sup. ≤ +0,5 pt | satisfait |
S3 (information) : couverture E2 par plante/φ dans `resultats-aptitude-bruit-colore-F10.json` ; **P5 (non-linéarité) : 33–34 % seulement** (les autres plantes : 100 %) ; familles retenues : FOPDT 597, SOPDT 240.

## Réserve de portée (à ne pas omettre)
1. **D0 s'abstient dans les 958 cas** et **toutes les 837 recommandations de E2 passent par la voie « apte »** : avec la ligne de base du banc (20 points), le profil de bruit n'est pas estimable (≥ 40 points requis, W9b) ; la porte retombe sur son critère blanc, rejette les résidus corrélés, et c'est l'estimation de variation de E2 (erreur de validation + écart entre essais) qui porte seule la décision. Le résultat établit donc la sécurité **de la voie estimée seule** sous bruit coloré (0/837), pas celle de la combinaison « porte sensible au bruit (G1E) + E2 » : elle fait l'objet de F10b (ligne de base de 100 points, protocole pré-enregistré avant exécution).
2. S2 est satisfait trivialement (D0 n'a aucune couverture ici) : la comparaison n'est informative qu'avec F10b.
## Limites
Synthétique ; AR(1) ; ligne de base courte ; ≠ qualification industrielle.
