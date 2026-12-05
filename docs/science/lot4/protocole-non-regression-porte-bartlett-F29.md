# Protocole pré-enregistré — non-régression des campagnes F23 (SOPDT) et F25 (intégrateurs en AR(1)) sous `validation_gate` 1.2.0 (F29) — v1.0, 2026-12-05, AVANT le banc et l'exécution

## Motif
F28 a intégré la variance de Bartlett (G2) dans le moteur (`validation_gate` 1.2.0) et n'a rejoué que F21. Les décisions de F23 (sécurité SOPDT) et F25 (D1 en AR(1) 0,9, SNR 200) ont été mesurées sous 1.1.0 : elles sont **non réexaminées** sous 1.2.0 (limite 2 de `resultats-integration-porte-bartlett-F28.md`).

## Plan : rejeu à l'identique, seul le moteur change
- **F29a** = banc F23 (`run_f23.py`, chaîne de production, P2/P3/P6 × SNR {20, 50, 200} × L {3, 5, 8}, indices 85000–85221, bruit blanc, 5 994 cas), analyseur `analyze_f23.py` **inchangé**.
- **F29b** = banc F25 (`run_f25.py`, I1/I2 × SNR {20, 50, 200} × L {2, 3, 5, 8}, bruit AR(1) 0,9, indices 87000–87199, 4 800 cas), analyseur `analyze_f19.py` **inchangé**.
- Les bancs `run_f29a.py` / `run_f29b.py` réutilisent ces bancs sans modifier la chaîne ; politiques adoptées **y compris `bartlett`**, forcées, assertées et inscrites dans chaque ligne (`run_f28_common`). Les indices sont ceux des originaux (rejeu à l'identique : la comparaison cas par cas est possible) ; moteur ec3ec36e.

## Critères (figés : ceux des protocoles d'origine, évalués par leurs analyseurs)
- **F29a** : S1 (SOPDT robustes inaptes, borne ≤ 1 %, n ≥ 367), S2 (toutes familles, ≤ 1 %), S3 (aucun cas P1 inapte et P0 non), comme F23.
- **F29b** : R1 (inaptes parmi les recommandations robustes de P1 : borne ≤ 1 %, n ≥ 367), R2 (aucun cas P1 inapte et P0 non), comme F25.
- **Information (non critère)** : nombre de cas dont l'issue (famille retenue, outcome P1) diffère de l'original ; couverture (recommandations, abstentions) original vs rejeu ; inaptes de P0.

## Décision préalable
Tous les critères satisfaits ⇒ les décisions de F23 et de F25 sont **confirmées sous 1.2.0** (synthétique). Un critère non satisfait ou non évaluable ⇒ le défaut `bartlett` n'est **pas** retiré automatiquement : analyse du mécanisme des cas concernés, publication, puis décision motivée (retour à `fisher` si une perte de sécurité imputable à G2 est démontrée). Aucun seuil modifié.

## Limites
Même synthétique, mêmes plantes et indices que les originaux ; F1/F2/F4–F7 et autres campagnes FOPDT ne sont pas rejouées ici ; ≠ qualification industrielle.
