# 6T — Contexte des chaînes locales

Contrat avant exécution. Une requête par écriture terminale de chaque instance ayant au moins un chemin simple de deux arcs #405. Vérifier 2115 chemins CV32E40P et 26402 CVA6. Réunir toutes les alternatives de longueur exactement deux vers cette écriture. Aucun choix d'un producteur favori.

Le témoin lexical bénéficie du découpage physique en opérandes #401, de la même instance et des mêmes prédicats qualifiés #405 et #406. Lier toute cible d'un seul token lorsque ce token figure à droite, sans consulter les symboles. Contrôler l'inclusion des triplets résolus avant comparaison. Publier les requêtes manquées séparément. C'est une ablation de la résolution des symboles, pas un agent lisant le RTL brut sans index.

Pour chaque ensemble, livrer les mêmes triplets JSON [fichier, numéro, ligne RTL] triés et dédupliqués par requête. Inclure les lignes de tous les prédicats if associés. Mesurer aussi les affectations seules pour isoler le supplément. Sans polarités ni graphe dans le coût des lignes, sans cache inter-requêtes ni coût de construction. Aucune conclusion sur la faisabilité temporelle. Conserver les gains nuls ou négatifs.

Oracle synthétique. Deux producteurs homonymes, un intermédiaire et un consommateur doivent donner deux chemins lexicaux, un seul après résolution. Un retour au site initial est exclu. Des tranches de lignes superposées ne doivent jamais être comptées deux fois.

## Mesure locale cl100k_base

| Configuration | Requêtes | Chemins lexicaux / résolus | Tokens hors prédicats | Tokens avec prédicats | Requêtes moins coûteuses |
|---|---:|---:|---:|---:|---:|
| CV32E40P | 526 | 2115 / 2115 | 90203 / 90203 | 108880 / 108880 | 0 |
| CVA6 RV64 | 3107 | 30503 / 26402 | 708461 / 700270 | 958749 / 950456 | 181 |

Toutes les requêtes sont appariées. Les 4101 chemins supplémentaires du témoin RV64 ne représentent que 8293 tokens après union des lignes. Gain de 0,86 % sur RV64 et nul sur CV32E40P. Les lignes incluent des prédicats pour 338 et 2490 requêtes résolues. Le témoin reçoit les mêmes informations de branches par site. Les requêtes sans chaîne résolue ne sont pas mesurées. Les homonymes dans des instances différentes ne sont jamais candidats. Ne pas extrapoler les 95,71 % de #404 à cette tâche.

Rejouer le workflow CVA6 jusqu'à rq-native-context. L'archive conserve les mesures par instance et site terminal avec empreinte des échantillons, des rangs et de la population.
