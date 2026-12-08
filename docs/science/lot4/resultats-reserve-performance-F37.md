# Résultats F37 — la réserve de marge de Performance ne prédit pas les dépassements de Ms

Protocole : `protocole-reserve-performance-F37.md` (commit e7244ce, antérieur à tout calcul). Pilote `run_f37.py`, sélection `select_f37.py`, analyse `analyze_f37.py` (règle figée appliquée sans modification). Données : `donnees-recourse/f37.jsonl.gz` (609 lignes) ; chiffres : `resultats-reserve-performance-F37.json`. Synthétique uniquement.

## Intégrité et identité
308 cas (F36ca, blanc : 8 inaptes + 300 tirés) et 301 cas (F36cb, AR(1) : 1 inapte + 300 tirés), 0 doublon, 0 plantage. Recalcul comparé aux lignes publiées de F36c : **décisions identiques sur 609/609** (inapte, stable, issue) ; 608 cas identiques à 1e-6, **1 cas (P6/L3/SNR20/101298) diffère de ≈ 1e-5 relatif** (Ms 2,339373 contre 2,339347 ; kp et Ti de la structure PID) : écart d'exécuteur numérique du même ordre que celui constaté en N36 (optimiseur du PID), sans effet sur aucune décision. Publié tel quel.

## Résultats (règle figée)
| Indicateur | Seuil (développement, signale les 8 inaptes) | Taux d'alerte, non inaptes — développement | validation | Inapte de validation signalé | Adopté |
|---|---|---|---|---|---|
| Réserve `2,0 − Ms pire cas` ≤ t | t = 0,117 | **76,7 %** | 57,7 % | **non** (réserve 0,242) | **non** |
| Écart d'incertitude `Ms pire cas − Ms nominal` ≥ t | t = 0,194 | **50,3 %** | **98,7 %** | oui (0,485) | **non** |
0 réglage instable parmi les 609.

## Décision
Aucun des deux indicateurs n'est adopté (taux d'alerte > 30 % dans les deux jeux pour l'écart, le seuil de développement ne se transfère pas ; la réserve n'est pas prédictive : l'inapte de validation a une réserve plus grande que la médiane). Les dépassements de Ms de Performance **ne sont pas prévisibles** par les grandeurs publiées par le moteur : cohérent avec M-B (erreur structurelle du zéro non minimum de phase, indétectable à SNR 20). **Aucune modification du moteur** ; Robuste/Équilibré intacts ; aucun seuil de Ms relevé.

## Conséquence
La limite de Performance reste déclarée telle quelle (Ms ≤ 2,0 sur le modèle et sa boîte ; dépassement réel observé sur ≤ 0,11 % des recommandations synthétiques, tous P6/SNR 20, 0 instable), avec les alternatives plus prudentes (Équilibré, Robuste) proposées à l'utilisateur. Un indicateur d'alerte fondé sur les grandeurs actuelles n'est pas justifiable ; toute amélioration exigerait une information nouvelle (par exemple détection du zéro RHP sur essais plus riches), hors périmètre gelé.

## Limites
Strate P6/SNR 20 unique, 9 positifs ; la sensibilité n'est donc pas estimable finement ; deux indicateurs seulement testés (le protocole interdisait d'en explorer d'autres, risque de surapprentissage).
