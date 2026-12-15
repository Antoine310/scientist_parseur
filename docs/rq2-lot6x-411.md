# 6X — Disponibilité des chemins par MCP

Avant mesure. Rejouer les 526 et 3107 adresses #407 via le client officiel en stdio. Comparer les triplets au graphe #405, les opérandes et sources à #401, les polarités aux appartenances AST #405 après validation #406. Livrer lignes originales et bornes des prédicats. Signaler toute adresse absente, ne pas tronquer de chemin et ne jamais interpréter une absence comme une indépendance. Limite de 256 Kio par réponse JSON structurée. Aucune élaboration, lecture de source ou exécution de commande dans le serveur.

## Consulter la vue

Installer l'extra mcp. Dans l'archive rtlprep-rq-native-packets, vérifier le SHA-256 du fichier de configuration avec la référence du rapport de rejeu provenant d'une CI de confiance. Démarrer le serveur isolé avec `python -m rtlprep.native_packets FILE SHA256`. L'outil rtl_native_chain prend instance et slot de l'écriture terminale. Le catalogue des adresses mesurées figure dans samples de rq-native-context. Le serveur lit uniquement l'instantané sélectionné au démarrage.

Dans paths chaque triplet va du producteur au consommateur. Les numéros sont les ordinaux du recensement dans l'instance demandée. writes conserve les deux opérandes. guards indique les couples ordinal de condition et bras yes (then) ou no (else) associés à chaque écriture. predicates fournit les lignes entières et les bornes en positions de début de token. Les indices de fichiers renvoient à files et checksums. Une absence de bras ne prouve aucune inconditionnalité. Le statut no_path_in_view ne permet aucune conclusion sur les autres vues.

## Deux rejeux locaux identiques

| Configuration | Requêtes | Chemins | Maximum JSON en octets |
|---|---:|---:|---:|
| CV32E40P | 526 | 2115 | 24780 |
| CVA6 RV64 | 3107 | 26402 | 77562 |

Le contrôle inclut l'absence de site et une adresse invalide. Les prédicats ont été confrontés aux lignes épinglées et les chemins énumérés dans le sens opposé au producteur. Le coût #407 concernait uniquement les lignes et ne s'applique pas aux réponses MCP complètes. Ces questions de développement ne constituent pas un jeu de test indépendant. Restent les priorités, les traversées multiports, les 576 refus du corps et la préparation d'un corpus réservé avant RQ3.
