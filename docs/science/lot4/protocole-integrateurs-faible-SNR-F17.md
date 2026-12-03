# Protocole pré-enregistré — instruction du résidu d'inaptes des intégrateurs à faible SNR (F17) — v1.0, 2026-12-03, AVANT le code et l'exécution

## Motif
F16 (`resultats-F1-integrateurs-profil-F16.md`) : avec l'incertitude de profil publiée (chemin de production), 5/1 100 réglages d'intégrateurs ont un Ms vrai > 2,0 (0,45 %, borne supérieure 1,06 %). Les 5 cas sont tous à SNR ≤ 50 (4 à SNR 20), 4 sur I2 à essai de longueur 2, Ms de 2,06 à 3,0 ; aucun inapte à SNR 200/1000. Lecture de F16 : risque résiduel **non démontré ≤ 1 %** et **mécanisme non établi** (la boîte d'incertitude ne couvre-t-elle pas le vrai procédé, ou le jugement aux sommets est-il pris en défaut ?). Les 5 cas de F16 ont servi à formuler l'hypothèse ; ils **ne sont pas réutilisés** ici.

## Hypothèses
- **H1 (sous-couverture)** : les inaptes sont des cas où le vrai (gain, retard) sort de la boîte d'incertitude utilisée par le réglage (`recommend` : demi-largeur = COVERAGE·SE équivalente de profil) ; le jugement aux sommets est alors correct pour la boîte mais la boîte est trop petite.
- **H2 (jugement aux sommets)** : le vrai procédé est dans la boîte mais le Ms vrai dépasse la limite : l'évaluation aux sommets est prise en défaut (F14 : 1/504, écart 1,15·10⁻⁴).

## Plan
Banc `run_f17.py` (importe `run_families` **sans modification** de la chaîne ; politiques adoptées, option de profil `MKR_F16_PROFILE=1`, identique à la production), restreint à **I1, I2 × SNR ∈ {20, 50} × longueurs {2, 3, 5, 8}**, indices **80000–80199** (200 par cellule ; 3 200 cas ; disjoints de F1, F15, F16). Reprise JSONL. Par réglage d'intégrateur (famille retenue `Integrateur`, réglage produit), le banc enregistre en plus : l'estimation (gain, retard borne haute), les erreurs-types équivalentes de profil, le vrai gain et le vrai retard du procédé, et l'indicateur « vrai ∈ boîte » (gain et retard, demi-largeur 2·SE ; `processVariationPercent` non fourni comme dans F1/F16).

## Critères (figés ; Clopper-Pearson bilatéral 95 %)
- **Q1 (principal)** : inaptes (Ms vrai > 2,0 ou instable) parmi les réglages d'intégrateurs : borne supérieure ≤ 1 % ; effectif minimal 367 sans inapte ; sinon « non satisfait » (ou « non évaluable » si l'effectif est < 367). Lecture par strate (SNR, longueur, famille) **descriptive**, sans seuil.
- **Q2 (mécanisme)** : parmi les inaptes, proportion dont le vrai (gain, retard) est hors boîte (H1) contre dans la boîte (H2) ; couverture de la boîte sur **tous** les réglages (gain, retard, conjointe).
- **Q3 (cumul)** : taux cumulé F16 + F17 sur les cellules SNR ≤ 50 (indices indépendants), avec borne.
**Décisions préalables.** Q1 satisfait ⇒ résidu borné, clôture de l'instruction ; aucune modification du moteur. Q1 non satisfait et H1 dominante (> 50 % des inaptes hors boîte) ⇒ la correction éventuelle (élargissement fondé sur la variation inter-essais déjà estimée par `fitness`, **pas** sur une constante nouvelle) fait l'objet d'un **second protocole** sur de nouveaux indices avant toute adoption. H2 dominante ⇒ renvoi à F14 et à une évaluation intérieure (second protocole). Aucun seuil, aucune limite d'objectif ni aucun critère de F1/F16 n'est modifié ; tout résultat défavorable est publié.

## Limites
Synthétique, bruit blanc, I1/I2 ; ≠ qualification industrielle ; ne couvre pas l'IPDT ni les intégrateurs à bruit coloré.
