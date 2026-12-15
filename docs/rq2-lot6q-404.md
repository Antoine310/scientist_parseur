# 6Q — Retrouver la ligne de déclaration d'un champ dans un autre fichier

Protocole avant mesure. L'appelant connaît l'instance, le site, le nom et le fait que la déclaration est externe au fichier d'usage. Inventorier tous les accès #401. Compter séparément les locaux et les définitions de macros, dont la définition seule ne suffit pas à documenter l'expansion. Garder une requête par occurrence élaborée et publier aussi le nombre de recherches lexicales distinctes (nom, fichier d'usage).

Sur les champs directs externes, comparer trois sélections du même RTL, sans fournir l'adresse cible aux deux premières.

1. Tous les identifiants homonymes dans les autres fichiers épinglés.
2. Même recherche en ignorant les noms précédés d'un point.
3. Déclaration résolue via le site #401.

Contrôler la présence de la coordonnée exacte avant comparaison. Publier les absences et ambiguïtés par stratégie. Mesurer sur intersection réussie uniquement, avec les mêmes triplets JSON [indice de fichier, ligne, texte original] triés et dédupliqués par ligne. Dictionnaire des fichiers commun supposé chargé. Coûts du lexer et du chargement séparés. Aucune hypothèse que le lecteur doit lire tous les candidats, aucune mesure d'un agent ou de la qualité d'un moteur de recherche sémantique concurrent.

## Résultats cl100k_base

| Configuration | Externes directs / accès | Locaux directs | Macros | Recherches distinctes | Tokens tous / filtrés / résolus |
|---|---:|---:|---:|---:|---:|
| CV32E40P | 37/42 | 5 | 0 | 16 | 892 / 424 / 424 |
| CVA6 RV64 | 8813/10264 | 1328 | 123 | 1104 | 37276805 / 3401578 / 145790 |

Aucune cible directe externe manquante. Sur CV32 le filtre suffit à isoler chaque cible. Sur RV64 il laisse plusieurs positions pour 7332 requêtes, et les lignes résolues représentent 4,29 % des tokens filtrés. Ce résultat porte sur la lecture exhaustive des listes à chaque requête, sans mutualisation entre instances. Une recherche interactive ou un cache pourrait réduire l'écart. Le repère #401 est partagé avec la sélection résolue, donc sa justesse sémantique ne se mesure pas par cette comparaison. Le contrôle lexical vérifie la présence du nom aux coordonnées attendues.

Les timings archivés couvrent le chargement de la vue et la création de l'index lexical. Ajouter séparément la construction #402 et les analyses amont pour toute étude de coût de bout en bout. Ni coût de session MCP ni mesure de réussite LLM.
