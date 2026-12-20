# H28 · Préparation des benchmarks et séparation des corpus

Départ [#579](https://github.com/Antoine310/scientist_parseur/pull/579)
9a66ba5. Protocole hors ligne uniquement. Préparer les expériences
pendant la fin des vérifications CI de H27. Aucun crédit attribué, aucune
inférence, aucun choix de modèle ou de tarif. Aucune fusion.

## Contrat antérieur aux nouveaux bancs

Trois volets à maintenir séparés.

1. **Diagnostic local public.** Reprendre les onze questions H20 avec
   leurs quatre entrées A, B, R et F vérifiées en [H27](h27-factorisation.md).
   Comparer des valeurs et les lignes d’écriture. Conserver les deux
   replis même si les messages R et F sont identiques. Les représentations
   peuvent donner directement une partie de la réponse.
2. **Chaînes publiques de processeur.** Ajouter deux familles, trois
   questions chacune, dont une entrée partiellement inconnue par famille.
   CV32E40P, du LSU à l’interface OBI. CVA6, des octets de la SRAM
   alignée aux deux mémoires derrière leurs enveloppes. A contient les
   fichiers complets numérotés et B les blocs et raccordements requis.
   P et Q reprennent le même cadrage que B, en remplaçant seulement les
   blocs combinatoires annoncés par les messages de H27b et H27c. Seul
   le contraste P/Q isole cette transformation. Maintenir les mêmes
   données et hypothèses par question. Conserver les statuts de refus.
   Établir les attentes par lecture manuelle avant simulation des modules
   originaux et vérifier les deux complétions des entrées inconnues.
3. **Réserve indépendante du lot 7.** Contrôler exclusivement les
   engagements publics. La réserve et ses corrigés restent scellés. Ne
   pas extrapoler les formats H27 à ses tâches ni réutiliser les deux
   cœurs de développement comme réserve. Aucune évaluation confirmatoire
   tant que les conditions de passage du [lot 7](lot7-reserve.md)
   et du lot 6 ne sont pas satisfaites.

## Conditions communes

Geler les prompts et leur ordre avant les appels. Pour chaque famille,
quatre bras, deux passages en ordre inverse, rotation du premier bras
par question. Un modèle à la fois, nouvelle session sans historique ni
outil pour chaque message. Aucune adaptation au résultat, aucune reprise
automatique. Garder les vues identiques comme contrôles de répétition,
sans les compter comme nouveaux cas indépendants. Distinguer une répétition
du même prompt d’une deuxième expérience indépendante.

Consigner exactitude, provenance, abstention justifiée, erreurs et coût
complet. Les explications, affirmations causales et citations supplémentaires
doivent recevoir une revue indépendante. Une réponse de référence relue
par son propre barème reste au stade de revue. Un verdict de réussite
scientifique ne peut pas découler de la préparation. Prévoir des contrôles
négatifs sur troncature, citation, contenu, confusion de front et certitude
injustifiée. Ne jamais exécuter le texte d’un candidat.

## Vérification des chaînes avant génération des messages

Attentes et barème dans `44b8262`. Sept instances vérifiées par chemin,
définition et paramètres après réélaboration des deux configurations.
Les bancs exécutent les modules originaux, octets vérifiés, isolés de
leurs parents. Les commandes sont injectées aux bornes des chaînes.
Elles ne démontrent ni l’accessibilité d’un état par programme, ni la
correction du CPU. Les inconnues désignent deux cas binaires possibles,
sans simulation à quatre états.

- **CV32E40P.** LSU et interface OBI, paramètres PULP_OBI à zéro,
  profondeur deux, TRANS_STABLE à un. Les quatre couples désalignement
  et acquittement donnent avant le front des masques `e, e, 1, 1`, une
  donnée `22334411`, des adresses `1001, 1001, 1000, 1000`, une requête
  constante et un incrément `0, 1, 0, 1`. Le premier contrôle s’est arrêté
  sur CASEINCOMPLETE, ligne 332. Le décodeur séparé de
  `data_misaligned_o` pose une valeur par défaut ligne 329 et traite
  explicitement les types 00 et 01. Le banc fixe 00. Seul le diagnostic
  exact est attendu au rejeu. Aucun changement de RTL.
- **CVA6 RV64.** SRAM de données du cache d’instructions, deux tranches
  de 64 bits, deux enveloppes et deux mémoires. Modèle de simulation
  derrière la directive de synthèse de l’enveloppe. Les quatre masques
  `0000, 0001, 0100, 0101` conservent l’octet huit à `88` après C2 et
  C3. C4 donne respectivement `88, 88, ff, ff` pour cet octet et
  `00, ab, 00, ab` pour l’octet zéro. Les trois diagnostics de H26
  restent exigés à l’identique. Aucune lecture initiale indéfinie notée.

Huit observations Verilator 5.040 concordantes, dont trois témoins
supplémentaires. Les deux questions à entrée inconnue utilisent des
trajectoires déjà comptées. Dix tests de références et de traces réussis.
Une observation de ces points ne fournit aucune preuve universelle.
