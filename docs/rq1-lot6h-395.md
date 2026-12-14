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

## 6I — Oracle des itérations et autres familles

Le parcours des entrées des tableaux generate actifs, indépendant des
ordinaux de visite, donne 5800 entrées pour 818 boucles RV64 et 546
pour 28 boucles CV32E40P. Exiger une bijection entrée, bloc visité et
paramètre local implicite de même nom, avec égalité de la valeur signée
et de l'indice élaboré. Tester une boucle décroissante non unitaire.
Distinguer ce fait de structure de la correspondance des tokens #391
sur les corps generate, appels, boucles procédurales, concaténations,
répétitions et motifs d'affectation. Ne pas inférer les valeurs produites.

Exécuter scripts.check_rq_native_constructs comme #395 avec le dossier
#395 avant la sortie. rtlprep-rq-native-constructs conserve les deux
contrats séparés. Les 5800 et 546 paramètres implicites sont tous reliés
par identité et valeur. Les plages complètes concordent pour 15074/15174
visites RV64 et 1312/1312 CV32E40P. Le résidu RV64 contient 62 séquences
différentes, 30 tokens non physiques, six formes non admises et deux
absences de syntaxe. Un appel conserve le nom appelé et le texte du site,
sans preuve du corps ni des effets de la fonction.
