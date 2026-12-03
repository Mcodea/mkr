# Protocole pré-enregistré — instruction des inaptes de F1 sur les intégrateurs (F16) — v1.0, 2026-12-03, AVANT le code et l'exécution

## Motif
`resultats-rejeu-politiques-adoptees-F15.md` : au rejeu, la chaîne B1 de F1 produit 54/1 099 réglages d'intégrateurs à Ms > 2,0 (SNR 20/50 uniquement), indépendamment des politiques (témoin historique identique). Hypothèse H : le banc F1 règle l'intégrateur avec les seules erreurs-types locales (`run_families.tune`, politique U0 de W8 : 8,1 % d'inaptes), alors que la production publie et utilise la région de profil à 99 % (`report["uncertainty"]["equivalentStandardErrors"]`, politique U2b de W8-v2 : 5/1 312, borne 0,89 %).
## Plan
Même banc F1 (`run_families.py`, rejeu `run_replay.py`, politiques adoptées), **un seul changement** : pour la famille `Integrateur`, `tune` utilise l'incertitude de profil publiée par le moteur lorsqu'elle existe (identique à `run_factorial3.tune` et à `fitness.guided_payload`). Indices d'origine + 50 000 (disjoints de F1, F15 et du reste). Bras : B1 « profil » (nouveau) ; B1 « local » (actuel) est relu du rejeu F15 pour comparaison sur la même population de procédés (indices différents : comparaison de taux, non appariée).
## Critères (figés ; Clopper-Pearson bilatéral 95 %)
- **P1** : inaptes (Ms vrai > 2,0 ou instable) parmi les réglages d'intégrateurs du bras profil : borne supérieure ≤ 1 % (effectif minimal 367 sans inapte).
- **P2** : les critères G1–G5 de F1, évalués par l'analyseur d'origine sur le bras profil, sont publiés ; G3/G5 sont lus sans modification de seuil.
**Lecture** : P1 satisfait ⇒ H soutenue (le banc F1 n'était pas représentatif de la production ; l'écart de F15 est un artefact de banc). P1 non satisfait ⇒ H réfutée : défaut de la production sur les intégrateurs à SNR ≤ 50, à instruire avant toute autre décision ; aucun seuil modifié.
## Limites
Synthétique, bruit blanc, I1/I2 ; ≠ qualification industrielle.
