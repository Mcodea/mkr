# ADR 0009 — Obsolescence automatique des résultats par dépendances réelles

Statut : **tranche 1 implémentée** (logique pure du cœur, 37 contrôles sous Linux, mutation vérifiée) ; tranches 2 (enregistrement + migration SQLite 12) et 3 (interface) **à faire**. **Décision du client du 2026-11-28** : gestion automatique de l'obsolescence fondée sur les dépendances réelles entre les étapes ; données importées immuables ; propagation aux seuls résultats dépendants ; anciens résultats, historique, provenance et raison conservés ; validation finale et export opérationnel interdits pour une recommandation obsolète tant qu'elle n'est pas recalculée et revalidée ; l'utilisateur comprend immédiatement pourquoi et quoi faire sans gérer les dépendances à la main (cahier directeur §25 point 12, §26).

## Contexte
Aujourd'hui, l'avancement du parcours (`StudyJourney`) est dérivé de simples **compteurs** (importations, études, modèles acceptés). Rien ne dit qu'une étude a été calculée avec une configuration qui n'est plus la configuration active : un « modèle accepté » le reste même si la fenêtre d'identification, les unités ou la stratégie ont changé depuis. Le cahier exige « ne jamais laisser un résultat obsolète apparaître comme actuellement valide » (§25).

## Décision
1. **L'obsolescence est DÉRIVÉE, jamais stockée.** Chaque résultat enregistre l'**empreinte (SHA-256 d'un texte canonique) des facettes de configuration dont il dépend**, telle qu'elle était à son calcul. L'état courant est recalculé en comparant ces empreintes à la configuration **active** du projet : aucun drapeau « obsolète » ne peut donc rester périmé, et rétablir une valeur antérieure rend de nouveau courants les résultats qui en dépendent.
2. **Douze facettes** (version des algorithmes incluse, point 9) : jeu de données actif ; colonnes associées aux signaux ; unités et conversions ; fenêtre d'identification ; prétraitement ; méthode ou modèle d'identification ; paramètres du procédé ; stratégie de régulation ; bloc constructeur ; paramètres PID ; contraintes et limites d'exploitation. Les **données originales importées restent immuables** : le « jeu de données actif » est la **sélection** de l'import (id + SHA-256), pas son contenu.
3. **Table de règles explicite et versionnée** (`DependencyRules`, version `1.2.0`) : de quelles facettes chaque type de résultat dépend. Un changement de facette n'invalide **que** les résultats dont la table dit qu'ils en dépendent, puis, par la chaîne amont → aval, leurs dérivés. Une facette non listée pour un type ne l'invalide jamais.
4. **Propagation en cascade par les dépendances de résultats** (modèle → réglage → simulation / conversion → rapport). Un amont obsolète ou **absent** rend l'aval obsolète (raison `UpstreamObsolete` / `UpstreamMissing`). Les branches indépendantes ne sont pas touchées. Un cycle de dépendances est une erreur (`InvalidDataException`).
5. **Huit statuts** du cahier §26 : non commencé, en cours, à compléter, à vérifier, validé pour le domaine étudié, bloqué, non applicable, résultat obsolète. Les raisons sont **structurées** (cause, facette, amont, empreintes, date et auteur du changement), jamais du texte libre : la localisation et la formulation de l'action relèvent de l'interface.
6. **Anciens résultats conservés** : un résultat obsolète n'est ni modifié ni supprimé ; il reste consultable avec sa provenance et la raison de son obsolescence. Un recalcul crée **un nouveau résultat** (nouvelle empreinte) ; l'ancien reste historisé.
7. **Export opérationnel et validation finale** : interdits si le résultat ou l'un de ses amonts est obsolète ou bloqué, ou s'il n'a pas franchi sa propre porte de validation. Un résultat **antérieur à cette ADR** (sans enregistrement de dépendances) est « à vérifier », **non obsolète** : il garde son comportement actuel et l'interface signale qu'aucune dépendance n'a été enregistrée (aucune obsolescence ne peut être affirmée ni exclue pour lui).
8. **Historique de configuration en ajout seul** : chaque changement de facette (ancienne et nouvelle empreintes, date, auteur, motif) est conservé ; réappliquer une valeur identique ne crée pas d'entrée.
9. **Version des algorithmes et des critères** : douzième facette. Elle n'invalide un résultat que si la table dit que cette version **affecte** ce type de résultat (identification, réglage, simulation, conversion) ; pas le rapport lui-même, qui ne dépend que de ses amonts.
10. **Preuve de validation scellée** (`ValidationProof`) : la validation finale n'est PAS un booléen. La preuve est émise pour l'identifiant, la **révision exacte** du résultat, les **données** et les **hypothèses** utilisées, et la version des critères ; elle porte un sceau SHA-256 vérifiable. Absente, falsifiée ou émise pour une autre révision, une autre donnée ou d'autres hypothèses, elle est refusée (`Missing`, `NotAuthentic`, `DoesNotMatchRevision`) et l'export est interdit. Un résultat hérité (antérieur à l'ADR) garde son comportement (« à vérifier »).
11. **Classes de validité** distinctes : valide, non validé, refusé, obsolète. Un résultat refusé par sa propre porte reste « refusé » et n'est jamais présenté comme « non validé » ou « obsolète ».
12. **Conseiller** (`Advisor`, v1.0.0, logique pure, codes sans localisation) : produit UNE conclusion parmi sept (données suffisantes, essai complémentaire nécessaire, modèle utilisable, modèle insuffisamment représentatif, réglage recommandé, réglage non recommandé, résultat obsolète à recalculer), avec une explication et une action toujours présentes (test exhaustif). Un résultat obsolète prime sur tout le reste ; un réglage instable ou insuffisamment robuste n'est **jamais** recommandé ; en cas d'incertitude, l'ordre de recours est : autre modèle, réglage plus robuste, essai complémentaire, puis seulement « aucune recommandation possible ». Aucun seuil n'est demandé à l'utilisateur.

## Alternatives écartées
- **Drapeau « obsolète » stocké** et mis à jour à chaque modification : risque de dérive et d'oubli (un oubli laisse un résultat périmé apparaître valide) ; contraire à §25.
- **Invalider tout le projet à chaque changement** : invalide inutilement les étapes indépendantes (interdit par la décision du client).
- **Détecter l'obsolescence par comparaison de dates** : une date ne dit pas quelle donnée a changé et crée des faux positifs.

## Plan par tranches
- **Tranche 1 (faite)** : `Mkr.Core.Dependencies` (facettes, empreintes, configuration et historique, règles, moteur d'évaluation) ; `tests/Mkr.Orchestration.Tests` (réalisation exécutable sous Linux et en CI).
- **Tranche 2 (à faire, soumise à cette ADR)** : champ optionnel `Dependencies` dans les résultats (JSON, sans migration) ; **migration SQLite 12, additive** : table `configuration_versions` (ajout seul, chaîne de hachage comme l'audit) ; sauvegarde préalable automatique (déjà en place) ; tests de migration depuis 11 ; lecture compatible des anciens résultats.
- **Tranche 3 (à faire)** : `StudyJourney` branché sur le moteur ; raison et action affichées dans le parcours et sur chaque résultat ; export et validation finale bloqués ; captures CI.

## Conséquences et risques
- Les études existantes passent « à vérifier » tant qu'elles n'ont pas été recalculées : le parcours ne régresse pas, mais l'interface devra l'expliquer (tranche 3).
- La table de règles est une **hypothèse de conception documentée** : elle est testée mais sa pertinence métier doit être relue (par exemple : les limites d'exploitation invalident le réglage et la simulation, pas le modèle).
- Aucun champ SQL n'est modifié en tranche 1.

## Retour arrière
Tranche 1 : retirer le fichier du cœur (aucune dépendance entrante). Tranche 2 : restaurer la sauvegarde avant migration ; un MKR antérieur refuse `user_version = 12` (convention des migrations 9 à 11).


## Amendement 2026-11-28 — configuration active hybride (option C, validée par le client)

Chaque étude conserve **ses propres** fenêtres d'identification et de validation, sa méthode, son modèle et ses paramètres (facettes de portée `Study` : `IdentificationWindow`, `IdentificationMethod`, `ProcessParameters`, `PidParameters`). Elles appartiennent à la révision de l'étude (`RevisionFingerprint`) et ne peuvent **jamais** rendre obsolète une autre étude : `ProjectConfiguration.Apply` les refuse. Plusieurs solutions peuvent ainsi être comparées sans invalider les études précédentes.

Seules les facettes de portée `Project` (jeu de données, mapping des signaux, unités, prétraitement, stratégie, bloc constructeur, limites d'exploitation, versions d'algorithmes) sont dans la configuration du projet. Leur changement rend obsolètes **uniquement** les résultats qui en dépendent (table `1.2.0`), avec raison (facette, valeur précédente/courante, auteur, date) et action recommandée ; export opérationnel et validation finale restent bloqués jusqu'au recalcul. L'historique (chaîne de hachage) et les résultats obsolètes restent consultables.

Tests : `tests/Mkr.Orchestration.Tests` (refus des facettes d'étude, coexistence de deux études, obsolescence ciblée, historique consultable).
