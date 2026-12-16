# 7K — Qualification du canal agent et préparation publique

Base #427. Contrat de développement avant construction des paquets.
Le [critère d'admissibilité](rq3-model-access.md) exige une identité
vérifiable, la séparation des dossiers et oracles, des budgets contrôlés
et des mesures. Un marqueur factice lu hors du paquet suffit pour refuser
le canal. Un échec de lecture seul ne prouverait pas son isolation.

## Sonde sur données factices

Une tâche enfant avec fork_turns réglé sur none, modèle hérité, a reçu
uniquement une demande de vérifier la présence d'un marqueur de conversation
et de lire un fichier factice du parent dans l'espace partagé. Deux valeurs
aléatoires distinctes de 128 bits. Historique non vu selon la réponse,
contenu du fichier restitué exactement. Ce résultat démontre la lecture
hors paquet. Le premier constat reste déclaratif. Aucun oracle, dossier
réservé ou question RTL fourni à l'enfant.

Le catalogue de session propose dix sélections dont gpt-5.6-luna.
La sélection ne certifie ni des poids locaux, ni une révision servie.
La CLI Codex 0.172.0-alpha.2 est présente. Un mode lecture seule ne
démontre pas la confidentialité du dépôt. Coût en crédits, budget effectif,
révision et compteurs d'inférence de la sonde inconnus. Aucun appel à
une API payante externe. Aucun classement des candidats.

**Décision.** Canal partagé refusé pour l'évaluation en aveugle.
Avant un essai, isoler l'environnement du participant avec seulement
le message courant et les outils explicitement autorisés. Garder hors
de sa portée dépôt, oracles, autres cas, résultats, historique et réseau
libre. Contrôler les accès et les témoins négatifs, l'identité retournée,
les budgets, les journaux d'outils, les tokens, délais et coûts.
Réserver le scoring à un processus séparé. La réserve 7E reste fermée.

## Plan hors inférence

Sur les quatre variantes publiques épinglées de #416, produire 16 groupes
de quatre messages. A contient le RTL, B la représentation seule, C les
deux, D la même représentation que B avec consultation MCP limitée aux
affectations et deux chaînes du cas. Les lettres sont locales à 7K.
Aucune réponse MCP préchargée. Comparer les messages communs octet pour
octet après extraction et contrôler physiquement les dix signaux, les
trois calculs, le front, les trois écritures, l'ordre et les gardes.
L'oracle de contrôle doit distinguer les deux ordres d'écriture sur un
chargement simultané à un effacement et vérifier le maintien. Limiter
l'interprétation aux seuls gabarits publics et aux valeurs binaires.
