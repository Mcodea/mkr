# Amendement au diagnostic automatique (engine/signal_diagnosis.py) — v1.1 (2026-11-28, écrit AVANT la modification)

## Défaut constaté (F-DIAG-1) : fausses alertes de saturation sur les essais conçus
La règle v1.0.0 prenait le maximum et le minimum **observés** pour les bornes de l'actionneur. Or un essai conçu séjourne légitimement à ses niveaux extrêmes. Mesures (script du jour, données inchangées) :
- essai par échelon construit 40 % → 50 % → 40 % : **100 % du temps** signalé à une borne (plateaux à 50 et à 40) ;
- S04, séquence pseudo-aléatoire (`complete_data.csv`, entrée pompe) : 2,2 % du temps, 12,3 % sur une fenêtre de 81 échantillons ;
- S03 (entrée continue) : 0 % (aucune fausse alerte).
Mon résultat précédent (« bornes d'actionneur retrouvées sans limite saisie » ; `resultats-diagnostic-automatique-S01-BC.md`) n'était **pas** démontré : sur S01 l'actionneur sature réellement à ses bornes 0 et 100 %, donc l'extremum observé coïncidait avec la borne. **Cette affirmation est retirée** ; le rappel de 100 % sur les pertes de capteur (règle indépendante, fondée sur un saut aberrant) n'est pas touché.

## Principe de la correction
Une saturation est, par définition, un séjour **à la limite physique** de l'actionneur ou du capteur, pas à un extremum observé. L'extremum observé ne peut donc pas la définir. Règle v1.1.0 :
1. les limites viennent, par ordre : **déclarées** (champ `limits` : limites d'actionneur de l'étude, déjà saisies dans l'application pour le réglage), sinon **conventionnelles pour une unité « % »** (0 et 100), sinon **aucune** ;
2. sans limites, le diagnostic le dit : **« saturation non évaluable (aucune limite connue) »** — il ne prétend jamais détecter ;
3. avec limites, saturation = séjour d'au moins 3 échantillons consécutifs à une valeur ≤ borne basse ou ≥ borne haute (MIN_RUN = 3, inchangé) ;
4. la **perte de capteur possible** (saut aberrant vers un extremum, Iglewicz & Hoaglin 1993) est inchangée.
Contrat : champs facultatifs `unit` et `limits` de `diagnose_signal` → `CONTRACT_REVISION` 5 (additif).

## Vérification pré-enregistrée (critères fixés ici)
(a) **Non-régression S01 B et C** : rappel des pertes de capteur inchangé (100 %), part de commande saturée = part de temps à 0 ou 100 % de la colonne `Control_Signal_pct` (unité « % »). (b) **Aucune fausse alerte** : 0 intervalle de saturation sur l'échelon synthétique 40 → 50 → 40 (unité %), sur une séquence pseudo-aléatoire synthétique entre 20 et 60 %, sur S03 (unité non « % » : « non évaluable ») et sur S04 (`U` en %, valeurs de 1,19 à 99,6 : aucun plateau à 0 ou 100). (c) **Détection** : un échelon qui sature réellement (monte jusqu'à 100 % et y reste) est détecté. Toute violation de (a) à (c) retire la correction et publie le motif.
