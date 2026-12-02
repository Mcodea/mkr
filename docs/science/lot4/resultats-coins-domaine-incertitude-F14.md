# Résultats — évaluation de robustesse aux coins du domaine d'incertitude (F14) — 2026-12-02

Protocole : `protocole-coins-domaine-incertitude-F14.md` (pré-enregistré avant le code). Banc `run_coins.py`, analyseur `analyze_coins.py`, données `donnees-recourse/f14.jsonl.gz`, chiffres `resultats-coins-domaine-incertitude-F14.json`. **504/504 cas calculés**, 0 plantage, 0 doublon, 0 refus du moteur (tous recommandés), cohérence moteur ↔ évaluation aux coins du banc : écart maximal 9·10⁻¹⁶ (le banc reproduit exactement le jugement du moteur).

## Résultats
- **C1 (dépassement de la limite à l'intérieur de la boîte) : 0 cas** sur les 504 (maillage 9 points/axe et maillage décalé 8 points/axe en milieux de mailles, Ms continu et Ms échantillonné).
- **C2 : l'hypothèse « le pire cas est à un sommet » est RÉFUTÉE dans 1 cas sur 504** (`τ2/τ1 = 0,3 ; θ/τ1 = 0,5 ; h = 0,4 ; performance ; bras quatre clés`) : le maximum intérieur dépasse celui des sommets de **1,15·10⁻⁴** sur Ms (limite 2,0 ; marge à la limite 5,2·10⁻³). Le pire point est au sommet pour gain, τ1 et retard mais **intérieur pour τ2** (τ2 = 1,3 × nominal, demi-largeur 0,4).
- Marge minimale à la limite sur l'ensemble : 1,6·10⁻⁴ (identique aux coins et à l'intérieur) ; 34 cas ont une marge < 0,01. Un écart intérieur comme celui observé (1,2·10⁻⁴) aurait donc **suffi à franchir la limite** dans le cas de marge minimale ; il ne l'a pas fait dans cette grille, ce n'est pas une garantie.

## Décision (règle du protocole : C1 = 0, C2 > 0)
Les coins sont déclarés **suffisants sur la grille testée seulement**, avec l'écart intérieur maximal publié (1,15·10⁻⁴). **Aucune garantie de sommet** : la note `robustness_judged_on_box_vertices` accompagne désormais toute recommandation quantifiée (moteur + écran de réglage, FR/EN, test déterministe) ; aucune limite d'objectif ni aucun seuil n'est modifié. L'évaluation sur un maillage plus dense (27/81 plantes, milieux d'arêtes et de faces) n'est **pas adoptée** : C1 = 0 ne la justifie pas selon le protocole, mais le cas C2 montre qu'elle serait la correction naturelle si un dépassement apparaissait ; à rouvrir par un nouveau protocole sur grille décalée si F13/F15 ou des données réelles en révèlent un.

## Limites
Plantes linéaires, boîte rectangulaire à paramètres indépendants, variation commune h ≤ 40 %, retards ≤ 2 τ1, τ2/τ1 ≤ 0,6 ; Ms seul ; aucun refus du moteur dans cette grille (la zone de refus n'est donc pas explorée) ; ≠ qualification industrielle.
