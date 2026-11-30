# Matrice de qualification (protocole §23) — état au 2026-11-28

Niveaux : 0 non développé · 1 développé non vérifié · 2 vérifié mathématiquement · 3 validé numériquement (simulation/synthétique) · 4 validé sur données expérimentales · 5 validé indépendamment à l'aveugle · 6 qualifié sur automate · 7 qualifié sur procédé industriel réel. **Aucun niveau n'est attribué sans preuve ; en cas de doute, le niveau inférieur.**

| Fonctionnalité | Niveau | Preuve / limite |
|---|---|---|
| Import CSV, qualité des données (comptages descriptifs) | 3 | tests synthétiques ; **ne détecte pas** les pertes de capteur codées par une valeur, ni la saturation, ni l'incohérence horodatage/cadence (constats F-S01-1 à 4) |
| Diagnostic automatique : saturation, perte de capteur possible, cadence (`signal_diagnosis.py`) | 4 (un banc) | rappel 100 % sur 9 812 pertes annotées (B+C), précision ≈ 99 %, saturation évaluée seulement avec limites connues (déclarées ou « % ») : 0 fausse alerte sur essais conçus après correction F-DIAG-1 ; **un seul banc, une seule convention de codage** ; intégré au parcours Diagnostic (Windows : Smoke sur le vrai moteur et contrôle graphique verts, capture relue) ; exclusion des fenêtres saturées avant identification : non faite |
| Identification FOPDT / SOPDT / intégrateur | 3 | campagnes synthétiques à vérité connue ; données réelles : TCLab (extrait) en régression seulement |
| Méthode de Broïda (28 %/40 %) | 3 | équations vérifiées, critère de plateau justifié ; capture réelle de l'interface (essai synthétique) |
| Critère d'erreur ARX automatique (bruit sans modèle, 3σ) | 1 (étudié, non adopté) | domine les limites fixes à bruit faible/modéré, ne maîtrise pas le risque à fort bruit ; critère d'adoption pré-enregistré non satisfait ; non appelé par le moteur |
| ARX 1.1.1 (excitation arbitraire, boucle ouverte) | 3 ; 4 (deux bancs, comportement de refus) | refus justifié sur S03 (non linéaire) ; correction F-ARX-2 (1.1.0 : transitoire écarté des tests de résidus) adoptée et vérifiée sur graines neuves ; **variante état initial (1.3.x) étudiée et RETIRÉE** (exception + régression de performance + critère (a) non satisfait pour la 1.3.2) ; **reste** : limite d'erreur saisie (F-ARX-1), abstention résiduelle ≈ 24 % des SOPDT adéquats à fort SNR ; fenêtres courtes ; pas d'aptitude à la régulation évaluée |
| Identification en boucle fermée (2 étapes) | 3, **expérimentale** | simulations (ADR 0006) ; sur S01 réel (ensemble A, régulateur adaptatif, 60 évaluations) : **0 acceptation** (30 refus `cl_time` — horodatages natifs en double ; 24 refus saturation ; 6 refus de la porte, gains incohérents) : refus justifiés, aucune utilité démontrée ; F-CL-1 (base de temps numérique) |
| Modèles d'ordre supérieur / non linéaires / multivariables | 0 | aucun module trouvé |
| Porte de validation (RMSE + lag-1) | 3 | étude synthétique tranche 1 ; non conclusive pour la comparer à d'autres critères |
| Nouveau critère (erreur de structure relative au bruit, E, C7) | 1 | étudié, **non adopté** (rapport tranche 1) |
| Réglage SIMC avec Ms sur coins d'incertitude | 3 (formules : 2) | références Skogestad 2003 ; coins = estimation, pas garantie |
| Stabilité (Nyquist + temps) | 2–3 | accord 120/120 ; durée finie ≠ preuve |
| Lambda, Ziegler-Nichols, Cohen-Coon | non audité | à vérifier dans `tuning_comparison.py` |
| Stratégies : cascade, feedforward, ratio, split-range, override, Smith, gain scheduling, MPC | 0 | aucun module de réglage trouvé |
| Sélection intelligente du modèle (aptitude à la régulation) | 1–3 partielle | comparaison sur la prédiction existante ; critère de régulation à consolider |
| Assistant d'essais | 3 | synthétique ; pas d'essai réel |
| Blocs PI_B, PIDFF, PID_INT, PID_Compact | 2 (conversion) / 3 (simulation du modèle) | documentation officielle ; **non testés chez le constructeur** ; **niveaux 6–7 : non atteints** |
| Obsolescence par dépendances, preuve de validation scellée | 3 | 37 contrôles + CI Windows ; câblage de bout en bout inachevé |
| Persistance SQLite (migration 12) | 3 | Smoke Windows vert (run 387) |
| Données réelles du protocole (S01, S03, S04) | inventoriées | téléchargées et contrôlées ; **aucune exploitation encore** ; D (aveugle) non réalisable |
| Interface Windows (WPF) | 3–4 visuel | captures réelles CI (identification, Broïda, simulation lues) ; pas de poste Windows utilisateur |
| Validation à l'aveugle | **non réalisée** | aucune séparation effective des accès |
| Qualification sur automate / procédé industriel | **non réalisée** | moyens matériels à définir par le client |

## Mise à jour 2026-11-29 — échelle de recours du réglage (ADR 0011)
| Élément | Niveau | Preuve / limite |
|---|---|---|
| Wrapper `tuning_recourse` 0.1.0 (A → B → abstention, stabilité interne échantillonnée avant Ms) | 2 (module + 13 tests) ; **NON intégré, non exposé dans le contrat IPC** | étude pré-enregistrée sur 8 400 cas synthétiques indépendants : H1 récupération 47,2 % [41,1 ; 53,4] < 50 % et H7 en échec → **référence `recommend.py` 1.2.0 conservée** ; H2–H6 satisfaits ; détails `resultats-echelle-de-recours.md` |
| Réglage de référence `recommend.py` 1.2.0 sur 6 854 cas synthétiques (FOPDT/PI) | 3 (synthétique) | risque de recommandation inapte 3,92 % [3,48 ; 4,41] sur tous les cas, **concentré dans les procédés de type Hammerstein (P5 : 25 %)** ; 0,18 % parmi les modèles que la porte de validation accepte (4/2 175) |
| Défaut F-REC-1 (Ms échantillonné du réglage pour gain négatif) | constaté, non corrigé | aucun effet mesuré sur la vérité ; correction à planifier avec test |
Une réussite ou un échec synthétique n'est **pas** une qualification industrielle indépendante (niveaux 6–7 non atteints).

| F-REC-1 corrigé (recommend 1.2.1) | 3 | 7 tests de symétrie, référence indépendante du Ms échantillonné ; impact mesuré sur 600 cas à gain négatif (`correction-F-REC-1.md`) |
| Échecs d'identification (18,4 %) et tolérance de mesure automatique | analyse 3 (synthétique) ; fonction `suggest_tolerances` niveau 2 (non branchée) | `resultats-tolerance-automatique.md` : 0 défaut numérique ; tolérance automatique non adoptée (C2, C4 en échec) |
| Orientation avant l'identification (acquisition ⟂ dynamique, adéquation, familles plausibles) | 3 (synthétique) | `resultats-orientation-identification.md` : v1 retirée (25 % de fausses autorégulations) ; v2 D1–D4, A1–A3 satisfaits ; limites : SNR ≳ 55, boucle fermée saturée 53 %, aucun jeu réel |
| Comparaison automatique de familles plausibles (`compare_families`) | 2 (module + 5 tests, **non branché**) | `resultats-comparaison-familles.md` : G3 échoué (42 % < 80 %) ; sécurité 4,5 % → 0,13 % inaptes émis ; lacune : pas de famille « intégrateur avec constante de temps » |
