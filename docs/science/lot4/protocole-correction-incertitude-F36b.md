# Protocole F36b — correction de l'incertitude de réglage (stabilité / robustesse / performance / couverture)

**Pré-enregistré avant tout code et toute exécution de F36b.** Origine : instruction F36a (`instruction-inaptes-F35-F36a.md`) : sur 16 cas rejoués, 23/24 réglages inaptes sont sûrs avec les vrais paramètres dans la même boîte ⇒ la cause dominante est l'**incertitude estimée** (retard sous-estimé, incertitude d'identification non représentée), non la règle SIMC ni l'évaluation aux sommets (≤ 0,20 d'écart de Ms). Synthétique uniquement ; aucune qualification industrielle.

## 1. Références (mécanismes visés)
- Bombois, Scorletti, Gevers, Van den Hof, Hildebrand, « Least costly identification experiment for control », *Automatica* 42(10), 2006 : ensemble d'incertitude issu de l'identification (ellipsoïde de confiance des paramètres), stabilité robuste et performance vérifiées **sur cet ensemble**.
- Gevers, Bombois, Codrons, Scorletti, Anderson, « Model validation for control and controller validation in a prediction error identification framework », *Automatica* 39, 2003 : validation orientée commande (le régulateur est validé sur l'ensemble, pas seulement le modèle).
- Raue *et al.*, *Bioinformatics* 25(15), 2009 : vraisemblance de profil pour intervalles de confiance d'un paramètre mal identifiable (compromis de paramètres).
- Åström & Hägglund, *Advanced PID Control*, 2006 ; Skogestad (SIMC), *J. Process Control* 13, 2003 : Ms comme mesure de robustesse (inchangé). Garpinger & Hägglund, IFAC 2014 : effet du modèle sur la conception.
- Résultat de recherche : aucune source trouvée combinant intervalle de retard par bootstrap/vraisemblance de profil et réglage PI(D) à Ms contraint pour des essais d'échelon courts : les candidats ci-dessous sont des **assemblages de méthodes reconnues**, à valider ici, non des méthodes déjà qualifiées.

## 2. Critères, séparés, pour F36b-2 (confirmation) — définis avant résultats
Inapte (vérité, inchangé) : boucle échantillonnée vraie instable ou Ms vrai > 2,0. **Aucun seuil de réglage ni limite d'objectif n'est modifié.**
- **S (stabilité) — BLOQUANT** : 0 réglage instable parmi les réglages recommandés (robuste, équilibré, performance, tous cas). Une seule instabilité observée ⇒ périmètre non qualifié expérimentalement, quel que soit le taux d'inaptes.
- **R (robustesse)** : pour *chaque* objectif, borne supérieure de Clopper–Pearson 95 % du taux d'inaptes parmi les recommandés ≤ 1 % si n ≥ 367 recommandés, sinon « non évaluable » (règle T1 historique). Perte majeure (Ms > 2,5) : 0.
- **P (performance conservée)** : parmi les cas où la chaîne F35 recommandait un réglage **sûr**, la part devenue abstention/refus est publiée par strate ; critère : ≤ 25 % (relatif, par objectif) — **choix d'ingénierie pré-enregistré, non constante scientifique** ; temps de réponse médian des réglages conservés publié (information).
- **C (couverture)** : part des cas où l'ensemble d'incertitude contient les vrais paramètres (retard compris) et rapport de couverture dans la bande de coupure ; **information et diagnostic de mécanisme**, critère seulement pour D1 (§3).
- **N (non-régression)** : famille par famille déjà prise en charge (équivalents de F21/F23/F24/F25/F33/F34, mêmes critères d'origine) : aucun critère d'origine violé ; sinon la correction n'est pas intégrée.
Inchangés : le moteur décide ; aucun paramètre statistique n'est exposé à l'utilisateur ; l'objectif reste une préférence qui n'annule jamais S/R.

## 3. F36b-1 — diagnostics et sélection (données de développement, **sans adoption**)
Banc : celui de F35 (familles P2/P3/P6, SNR 20/50/200, L 3/5/8 ; bruit blanc `START 96000`, AR(1) 0,9 `START 97000`, `COUNT 222` chacun ; indices > 95221, non utilisés ailleurs, à revérifier avant exécution), chaîne `run_f19`, politique 1.3.0.
- **D1 (calibration du retard)** : couverture du vrai retard par `[retard, retard+onset]` et par `[retard, borne haute de boîte]`, par famille/bruit, avec IC de Clopper–Pearson. Hypothèse H1 : couverture ≪ 95 % pour SOPDT. Réfutée si ≥ 90 %.
- **D2 (non-identifiabilité)** : ajustement SOPDT sur la borne τ₂≈τ (écart < 1 %) × sous-estimation du retard (< 0,7 × vrai) × inapte : test exact de Fisher bilatéral, α = 0,05. Sans association, K-B est abandonné.
- **D3 (validation croisée orientée commande)** : taux de détection (réglage inapte rejeté) et de fausses alarmes (réglage sûr rejeté) de K-A.
- Candidats (rien d'autre n'est testé ; chacun sans paramètre libre) :
  - **K-A** : modèle de l'essai échangé M′ (déjà calculé par `fitness`) ; le réglage est jugé sur la boîte **englobante** de M et M′ ; re-réglage SIMC contre cette boîte, sinon abstention `identification_inconsistent_between_trials`.
  - **K-B** (si D2 conclut) : intervalle de retard par **vraisemblance de profil** (seuil χ² 95 %, convention) pour SOPDT, remplaçant `[retard, retard+onset]` ; boîte de retard issue de cet intervalle ; sinon refus `delay_not_identifiable`.
  - **K-C** : boîte → **ellipsoïde de confiance 95 %** des paramètres (covariance de l'estimateur, bruit corrigé du lag-1 par K1 / estimateur sandwich), évaluation de la boucle sur son enveloppe ; si le procédé n'admet pas de covariance fiable : abstention.
  - Combinaisons : K-A+K-C, K-A+K-B.
- **Règle de sélection (figée)** sur les données de développement : on retient la solution **la plus simple** (K-A < K-B < K-C < combinaisons) qui satisfait S et R sur développement avec P ≤ 25 %. Si aucune ne les satisfait : pas de F36b-2 ; F36c (nouvelle conception) après publication du résultat défavorable.
Chaque candidat est évalué sur les **mêmes cas** (reprise JSONL, clé unique) et sur les 18 cas inaptes de F35 (vérification de correction).

## 4. F36b-2 — confirmation (données indépendantes)
Candidat retenu en F36b-1, **code figé et épinglé**, indices neufs `98000` (blanc) et `99000` (AR(1)), `COUNT 444` chacun, mêmes strates ; campagne via `campagne.yml` (§7 bis), vérification d'intégrité, recalcul de 10 clés ; critères S, R, P, C, N du §2. Puis F36b-3 : non-régression N sur les campagnes de familles prises en charge, avec les critères d'origine.

## 5. Intégration et comportement du moteur
Intégration uniquement si S et R et P et N satisfaits. L'interface n'est pas modifiée : les nouveaux motifs de refus/abstention n'ajoutent que des codes moteur (textes de l'interface traités par les mécanismes existants de motifs ; tout changement visuel reste soumis à autorisation). Si la stabilité/robustesse n'est pas établie, le moteur **refuse de qualifier le réglage de robuste**, cherche un réglage alternatif justifié (objectif moins agressif sur la même boîte) ou explique quelles données manquent ; il ne présente jamais l'absence de preuve comme une incompatibilité démontrée.
## 6. Limites connues d'avance
Cas P6 en bruit blanc : erreur structurelle (zéro RHP) non détectable à SNR 20 ; la correction retenue ne peut la corriger que par l'incertitude/abstention, non par détection ; à publier telle quelle. Le périmètre ne couvre ni données physiques, ni boucle fermée, ni qualification industrielle.
