# Objectif 9 — Sélection adaptative de la représentation RTL

[Plan actuel, critères de sortie et journal des objectifs 8 et 9](roadmap-objectifs-8-9.md)


**Décision du [lot 8](lot8-aiguillage.md) · reporter la sélection adaptative.**
Le coût des entrées seul ne justifie aucun sélecteur. Reprendre O9-A
avec les comparaisons appariées d'O8-J. Les [trois vues illustrées](representations-rtlprep.md)
restent des conditions expérimentales distinctes.

**RQ4.** Une sélection adaptative des représentations RTL améliore-t-elle
le compromis entre exactitude du raisonnement, tokens, coût et latence
pour différents LLM, face à la meilleure stratégie fixe applicable ?

L'utilisateur pose sa question normalement. Étudier trois responsabilités
possibles pour le choix initial et les reprises. Le modèle peut sélectionner
un outil, un composant déterministe en amont de RTLPrep peut choisir la
vue, ou le modèle peut exprimer le besoin et déléguer le choix de la vue.
Conserver une option de retour au RTL original et la possibilité d'abstention.
Aucune architecture retenue à ce stade. Ne pas imposer à la question la
réponse attendue, les lignes utiles ou un choix d'outil.

## Décider si l'expérience est utile

1. Observer par tâche les écarts entre fichiers bruts, extraits ciblés,
   connaissances RTLPrep et, quand disponible, représentation hybride.
   Rechercher des inversions de classement reproductibles à qualité comparable.
2. Séparer les caractéristiques accessibles avant décision (nature du
   besoin, taille, hiérarchie, estimation de coût) des informations achetées
   par consultation et des annotations de l'oracle. Comptabiliser l'analyse
   initiale, les erreurs, les reprises, l'indexation amortie et les appels
   de modèle, y compris ceux du sélecteur. Un classement idéal a posteriori
   ne constitue qu'une borne exploratoire.
3. Si le bénéfice potentiel couvre ces frais, figer les règles sur un jeu
   de développement. Comparer les trois approches aux politiques fixes sur
   des familles et architectures réservées, avec les mêmes budgets, modèles,
   questions et barèmes. Mesurer aussi la fidélité des citations, les
   abstentions et les conclusions causales injustifiées.
4. Si une stratégie fixe suffit ou si les écarts sont incertains, conserver
   ce résultat et reporter ou écarter l'aiguillage. Ne présumer aucun gain.

Le [pilote Q7](objectif-8-benchmark.md) collecte des métadonnées descriptives.
Il n'implémente aucun sélecteur. Le moteur, les dettes historiques et les
axes A–K restent prioritaires.
