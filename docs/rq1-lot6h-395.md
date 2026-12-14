# Lots 6H à 6K — Périmètres et préparation des essais

## 6H — Oracle des identifiants

Reprendre sans déduplication les ordinaux #379 extérieurs à #394. Sur
RV64 le sondage relève 5800 paramètres d'itération (IdentifierName)
et 2509 paramètres avec Declarator. Les premiers ne constituent pas
5800 déclarations écrites. Pour chaque nom explicite, contrôler le
token physique entier et l'identité élaborée. Pour un accès membre
exiger aussi le token du champ de déclaration, le point et la résolution
en Field. Deux champs homonymes doivent rester distingués par leur
déclaration. Ni une valeur ni une équivalence de type ne s'en déduisent.

Exécuter scripts.check_rq_native_identifiers avec les manifestes, les deux
racines CV32E40P et CVA6, la référence #379 et une sortie neuve. L'archive
rtlprep-rq-native-identifiers conserve les ordinaux par instance. RV64
donne 25671 noms contrôlés dont 8368 couples accès et déclaration, 1806
absences de syntaxe, 113 champs sans nom physique ancré et 5800 paramètres
implicites. CV32E40P donne 2639 noms dont 42 couples, une absence de
syntaxe et 546 paramètres implicites. Un nom ne qualifie ni l'initialiseur
ni la largeur. L'instance racine n'a pas d'instanciation source.
