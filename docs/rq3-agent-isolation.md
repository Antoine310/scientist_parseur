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

## Résultat hors inférence après gel 856b1ef

Le contrôleur construit 64 messages à partir des 44 fichiers publics
épinglés par 7F. Un seul message est destiné à un participant futur.
Le rapport multi-bras reste réservé au contrôleur. Vérification des
empreintes, des positions physiques et des contenus communs.

| Bras 7K | Contenu visible prévu | Octets JSON compacts sur 16 questions |
|---|---|---:|
| A | RTL brut | 30 492 |
| B | Représentation structurée seule | 41 964 |
| C | RTL et représentation | 48 364 |
| D | Représentation et description des trois appels autorisés | 45 548 |

La représentation seule coûte ici 37,6 % de plus en octets que le
message brut. Aucune mesure de tokens ou de gain cognitif. Les 12
appels MCP de vérification ont été exécutés par le contrôleur, trois
par variante, auprès des deux serveurs stdio. Les tailles D excluent
les réponses, le transport et les schémas de découverte. La liste
d'appels ne constitue pas un contrôle d'accès. Le routage interactif
cloisonné reste à mettre en œuvre. Les identifiants de slots de D
restent un facteur de confusion possible à examiner.

Les déclarations et affectations proviennent de l'index et des sites
physiques RTLPrep. Les règles de garde, la largeur, le rôle et la
résolution des écritures sont interprétés par un adaptateur limité au
gabarit public connu, à un processus, entrées stables et valeurs binaires.
La représentation conserve l'ordre des écritures, y compris celles
supplantées. Elle ne contient ni stimulus résolu ni valeur attendue.
Aucune extension de couverture du moteur général ou preuve CPU.

Contrôle séparé des expressions, des écritures activées pour les 16
combinaisons de commandes et de la valeur suivante par une équation
directe pour chaque paire (d, q précédent). Par ordre d’écriture,
4 096 cas en largeur 4 et 1 048 576 en largeur 8, soit 2 105 344
comparaisons Python. Aucun écart. Ces calculs ne sont ni une nouvelle
simulation RTL ni une preuve formelle. Le maintien pour chaque ancien
état autorise plusieurs valeurs si l'historique manque.

### Reproduction

Avec OLD pointant vers le paquet public 7G, depuis la racine du dépôt
avec les dépendances MCP du projet. Aucun fournisseur nécessaire.

```sh
python -m scripts.rq3_agent_packets "$OLD/conditions" > packets.json
python -m scripts.check_rq3_agent_packets "$OLD/conditions" "$OLD/oracle"
python -m pytest -q tests/test_rq3_agent_packets.py
```

Empreinte de packets.json avec saut de ligne final
`9d9090930ba9181038644326eff5d0bb8dc9c9c1957554d1dc8cc9c784d7547d`.
Pour la suite, qualifier un canal sans accès aux fichiers partagés
avant tout essai GPT à l'aveugle. Garder les évaluations A–K, les
témoins remappés et les résultats antérieurs séparés de cette préparation.
