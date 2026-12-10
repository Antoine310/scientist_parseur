# Reprise du moteur RTL après la #291

La base est la [#291 certifiée](https://github.com/Antoine310/scientist_parseur/pull/291#issuecomment-7571048889)
sur `2b5296e6e0b5a7c96b5ae43261fc1509b5f8d87f`.
La [finalité v1.1](roadmap-pilotage-2026-12-08.md#01-finalité-scientifique--clarification-du-9-décembre-2026)
guide les trois lots. Le moteur produit des représentations
d'expressions réutilisables. Les preuves et observations
qualifient leurs contrats. L'essai apparié mesure ensuite
leur éventuelle utilité pour un agent.

| Lot | Axes | Travail |
| --- | --- | --- |
| 1 | A1/B1/C1 | Reconstituer les résidus exacts, composer des conversions binaires et des positions sous contraintes de type. |
| 2 | D1/F1/G2–G3 | Qualifier un périmètre d'écritures de `DECODE`, puis transférer un contrat du moteur sur du RTL CPU distinct. |
| 3 | I1/I2/K1 | Geler un protocole, un barème et des paquets comparables, puis exécuter un essai apparié. |

## Corpus réservé avant adaptation

Pour l'évaluation indépendante du projet, réserver deux unités
OpenTitan et leurs dépendances au commit
`fc1fb41c808f8d22a992c6e6240264126e4af788`. La sélection
s'appuie sur le registre des contrats antérieurs et les noms
dans l'arbre Git. Le contenu de ces unités est réservé jusqu'au
gel du moteur et du protocole.

| Chemin | Blob Git |
| --- | --- |
| `hw/ip/prim/rtl/prim_packer.sv` | `96f4b77626ee284491bc9e7e544fa3ae6d52e335` |
| `hw/ip/prim/rtl/prim_count.sv` | `5b941dbd11e9486f961a070eb99277ac203cf3b9` |

La calibration et l'ajustement des règles restent sur les corpus
de développement. La séparation porte sur les manipulations
faites dans RTLPrep. Ces sources publiques peuvent avoir été
rencontrées pendant l'entraînement des modèles.

## Premier contrat du moteur

Le catalogue #180 contient 160 sites ouverts du cœur et 15
de l'ALU. Les empreintes des trois entrées sont comparées
aux rapports qui servent à lire les chemins exacts. La première
population comprend onze RHS littéraux à deux conversions
dans le cœur et aucun dans l'ALU. Quatre feuilles nommées à
deux conversions forment une population distincte.

Composer les étapes depuis la feuille vers la cible. Un passage
entre deux et quatre états exige largeur et signe identiques.
Le domaine expérimental reste binaire. Les étapes suivantes
distinguent identité de largeur, troncature des bits hauts,
extension à zéro et extension du signe. Un élargissement
avec changement simultané de signe reste refusé, car l'AST
Slang 12.1 omet le type interne de conversion. Les annotations
de repliement servent à corroborer une valeur reconstruite.
Le résultat décrit la valeur du RHS au site et les positions de
la cible. Les gardes, la portée des NBA et les états X/Z
restent en dehors de ce contrat local.
