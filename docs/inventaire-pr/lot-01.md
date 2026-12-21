# Lot 1 · De l’élaboration aux requêtes ciblées

[Révision de référence](https://github.com/Antoine310/scientist_parseur/commit/0b4ecc218c027f25f62e21e1697e2b7936d26374) · PR 1 à 149, hors nº 49 · 148 PR fusionnées, dont 146 directement dans main

**Pour retrouver une information sur une sortie**, commencer par les PR 131 et 132. La consultation sépare le fait local des pistes d’exploration. Pour vérifier ce qui manque, voir les PR 102 et 126. Pour les écritures concurrentes d’un processus, voir la PR 130.

## Ce qui a été vérifié

Les 148 listes de modifications couvrent 841 chemins distincts. Parmi les 117 fichiers Python directement sous `rtlprep/` concernés, 30 sont identiques dans la copie locale v6 candidate. Lors des 46 projections de référence, seules des fonctions de `manifest.py` et de `runner.py` ont été appelées dans ce groupe de 117 fichiers. Les 46 vues régénérées correspondent aux textes archivés et leur expansion restitue la v5 corrigée. Ce profil exclut les imports et les commandes d’analyse séparées.

Les 651 tests sélectionnés sur main ont réussi sur 24 fichiers de tests, ainsi que les 231 tests de la copie v6. Des fonctions de 47 des 117 fichiers ont été observées dans les corps des tests de main. Un fichier partagé entre plusieurs PR ne prouve pas l’utilisation de chaque modification. Les essais ne couvrent pas toute la CI historique et ne mesurent pas la précision des réponses d’un modèle.

## Limites à conserver dans tout réemploi

- **Fraîcheur.** Les définitions de `load_design`, `common_slang_args` et `fingerprint` de la PR 1 ont le même arbre syntaxique sur main et dans la v6. La dernière fonction lit les sources déclarées et le chemin des répertoires d’inclusion. Sur un module dont la largeur dépend de `localparam int W` dans un en-tête inclus, changer seulement W de 4 à 8 modifie la vue tout en laissant cette empreinte identique. Pour contrôler un rapport, vérifier aussi les fichiers effectivement ouverts.
- **Influence.** Dans un exemple synthétique de mux de 4 bits, le sélecteur conserve quatre relations de contrôle lorsque les deux branches lisent la même source. Le graphe seul ne prouve donc pas une influence effective.
- **Temps.** Sur une chaîne synthétique de trois registres, la remontée des sources s’arrête au changement d’horloge. Les tables de la PR 130 distinguent deux écritures successives de deux branches exclusives lorsque les deux autorisations sont actives.
- **Couverture.** La PR 144 cartographie deux mots de 32 bits. Elle laisse l’occupation de la FIFO indéterminée. La PR 132 ajoute, sur l’exemple testé, deux pistes exploratoires sans modifier le fait strict.

## Inventaire par PR

Les rôles et pistes de réemploi servent à orienter une investigation. Les essais sont ciblés et portent sur les versions figées, sans rejeu individuel de chaque révision historique.

| PR | Rôle proposé | Apport, réemploi ou limite à vérifier |
|---:|---|---|
| [1](https://github.com/Antoine310/scientist_parseur/pull/1) | Usage | Relire le manifeste et former les arguments Slang. load_design, common_slang_args et fingerprint sont observés pendant la projection. |
| [2](https://github.com/Antoine310/scientist_parseur/pull/2) | Documentation | Point d’entrée pédagogique à confronter à la CLI actuelle avant de guider un nouveau contributeur. |
| [3](https://github.com/Antoine310/scientist_parseur/pull/3) | Documentation | Retrouver les objectifs scientifiques et vérifier lesquels ont un indicateur mesuré. |
| [4](https://github.com/Antoine310/scientist_parseur/pull/4) | Contrôle | Réutiliser les refus pour un AST mal formé ou issu d’un autre top. Le générateur natif suit un autre parcours. |
| [5](https://github.com/Antoine310/scientist_parseur/pull/5) | Contrôle | Comparer la version et les options de Slang avant d’attribuer un écart à une règle RTL. |
| [6](https://github.com/Antoine310/scientist_parseur/pull/6) | Analyse | Rattacher un signal à son instance et à ses sources pour expliquer une sortie. |
| [7](https://github.com/Antoine310/scientist_parseur/pull/7) | Analyse | Suivre les entrées d’une sortie en séparant données, contrôle, événements et ports. Vérifier les omissions avant tout élagage. |
| [8](https://github.com/Antoine310/scientist_parseur/pull/8) | Analyse | Garder une régression sur case, concaténations et index dynamiques. Une branche observée peut être inaccessible. |
| [9](https://github.com/Antoine310/scientist_parseur/pull/9) | Banc | Rejouer les formes réelles du décodeur CV32E40P quand un cas synthétique passe seul. |
| [10](https://github.com/Antoine310/scientist_parseur/pull/10) | Analyse | Résoudre les constantes et les énumérations pour éviter de les compter comme fils libres. |
| [11](https://github.com/Antoine310/scientist_parseur/pull/11) | Banc | Réutiliser compteur et automate pour comparer des traces avant et après un changement de format. |
| [12](https://github.com/Antoine310/scientist_parseur/pull/12) | Banc | Reprendre les propriétés locales de reset et de progression. Contrôler les hypothèses du banc. |
| [13](https://github.com/Antoine310/scientist_parseur/pull/13) | Banc | Tester les transformations avec une paire équivalente et une mutation volontairement différente. |
| [14](https://github.com/Antoine310/scientist_parseur/pull/14) | Banc | Vérifier sur le popcount réel les bornes d’une preuve d’équivalence. |
| [15](https://github.com/Antoine310/scientist_parseur/pull/15) | Interface | Exposer une interrogation en lecture seule sur des résultats calculés hors ligne. |
| [16](https://github.com/Antoine310/scientist_parseur/pull/16) | Banc | Comparer taille et couverture des graphes sur une entrée commune, en consignant les versions. |
| [17](https://github.com/Antoine310/scientist_parseur/pull/17) | Banc | Conserver le laboratoire CSR comme cas de contrôle d’accès documenté et isolé. |
| [18](https://github.com/Antoine310/scientist_parseur/pull/18) | Interface | Vérifier la fraîcheur d’un rapport avant de répondre sur un signal. |
| [19](https://github.com/Antoine310/scientist_parseur/pull/19) | Analyse | Utiliser la structure des expressions pour différencier opérandes et résultats. |
| [20](https://github.com/Antoine310/scientist_parseur/pull/20) | Analyse | Rendre explicite le contexte if ou case et les événements qui déclenchent un processus. |
| [21](https://github.com/Antoine310/scientist_parseur/pull/21) | Analyse | Récupérer l’ordre local des écritures non bloquantes. Ne pas déduire une priorité entre processus. |
| [22](https://github.com/Antoine310/scientist_parseur/pull/22) | Analyse | Retrouver quels bits d’une concaténation alimentent une tranche de sortie. |
| [23](https://github.com/Antoine310/scientist_parseur/pull/23) | Contrôle | Publier les portions omises avec les observations pour repérer les vues incomplètes. |
| [24](https://github.com/Antoine310/scientist_parseur/pull/24) | Analyse | Repérer le maintien et les motifs de reset. Vérifier la polarité et l’événement avant de les affirmer. |
| [25](https://github.com/Antoine310/scientist_parseur/pull/25) | Contrôle | Relier un résultat à la simulation ou à la propriété exacte qui le justifie. |
| [26](https://github.com/Antoine310/scientist_parseur/pull/26) | Outillage | Reprendre la liste d’outils pour qualifier l’environnement, sans lancer l’installateur. |
| [27](https://github.com/Antoine310/scientist_parseur/pull/27) | Outillage | Importer les listes de sources en conservant ordre et racines autorisées. |
| [28](https://github.com/Antoine310/scientist_parseur/pull/28) | Banc | Reprendre le protocole de sélection de modules externes et compter les refus. |
| [29](https://github.com/Antoine310/scientist_parseur/pull/29) | Analyse | Distinguer les signaux homonymes dans des blocs generate. Travail fusionné sur une branche intermédiaire. |
| [30](https://github.com/Antoine310/scientist_parseur/pull/30) | Intégration | Rattacher le correctif de portée de la nº 29 à main. Ne pas compter deux fonctionnalités. |
| [31](https://github.com/Antoine310/scientist_parseur/pull/31) | Analyse | Vérifier qu’un événement implicite et un front explicite restent distincts. |
| [32](https://github.com/Antoine310/scientist_parseur/pull/32) | Analyse | Découper les destinations concaténées en vérifiant les largeurs. |
| [33](https://github.com/Antoine310/scientist_parseur/pull/33) | Analyse | Distinguer une sélection statique de bits et une initialisation déclarative. |
| [34](https://github.com/Antoine310/scientist_parseur/pull/34) | Analyse | Suivre les sélections imbriquées en conservant l’identité de l’expression. |
| [35](https://github.com/Antoine310/scientist_parseur/pull/35) | Banc | Reconstituer la configuration du décodeur CVA6 avant de comparer deux vues. |
| [36](https://github.com/Antoine310/scientist_parseur/pull/36) | Analyse | Suivre les lectures de champs de configuration structurés dans une instance donnée. |
| [37](https://github.com/Antoine310/scientist_parseur/pull/37) | Analyse | Conserver le champ écrit et le signal englobant lorsque la position exacte manque. |
| [38](https://github.com/Antoine310/scientist_parseur/pull/38) | Analyse | Retrouver les tranches écrites dans les processus sans extrapoler une valeur finale. |
| [39](https://github.com/Antoine310/scientist_parseur/pull/39) | Analyse | Valider taille et ordre des segments pour les réplications. |
| [40](https://github.com/Antoine310/scientist_parseur/pull/40) | Analyse | Préserver les inversions bit à bit et tester les variations de largeur. |
| [41](https://github.com/Antoine310/scientist_parseur/pull/41) | Banc | Réutiliser la mutation négative sur opérateur unaire. Vérifier séparément son intégration à main. |
| [42](https://github.com/Antoine310/scientist_parseur/pull/42) | Banc | Séparer le calcul de référence de l’algorithme de décompression CVA6. |
| [43](https://github.com/Antoine310/scientist_parseur/pull/43) | Banc | Tester les immédiats signés et les limites de C.LI. |
| [44](https://github.com/Antoine310/scientist_parseur/pull/44) | Banc | Diversifier les familles d’instructions comprimées et leurs cas limites. |
| [45](https://github.com/Antoine310/scientist_parseur/pull/45) | Contrôle | Confronter les correspondances de bits aux observations du décodeur. |
| [46](https://github.com/Antoine310/scientist_parseur/pull/46) | Banc | Tester la temporalité sur la pile d’adresses de retour de CVA6. |
| [47](https://github.com/Antoine310/scientist_parseur/pull/47) | Contrôle | Détecter une priorité locale incohérente en inversant deux écritures simultanées. |
| [48](https://github.com/Antoine310/scientist_parseur/pull/48) | Banc | Reprendre les propriétés de reset et d’activation de cette pile. |
| [50](https://github.com/Antoine310/scientist_parseur/pull/50) | Outillage | Réinstaller les sources externes par révision figée pour éviter une dérive du corpus. |
| [51](https://github.com/Antoine310/scientist_parseur/pull/51) | Priorité | Remonter une chaîne séquentielle. Interrompre la remontée lorsque l’événement change. La latence reste à établir. |
| [52](https://github.com/Antoine310/scientist_parseur/pull/52) | Analyse | Relier les dépendances par les ports hiérarchiques sans confondre deux instances. |
| [53](https://github.com/Antoine310/scientist_parseur/pull/53) | Contrôle | Recenser fonctions, boucles et sélections que l’analyse de base laisse ouvertes. |
| [54](https://github.com/Antoine310/scientist_parseur/pull/54) | Priorité | Retrouver une tranche de sortie par bit avec son affectation d’origine. Conserver les cas non résolus. |
| [55](https://github.com/Antoine310/scientist_parseur/pull/55) | Banc | Mesurer mémoire et durée séparément des résultats fonctionnels. |
| [56](https://github.com/Antoine310/scientist_parseur/pull/56) | Banc | Conserver un témoin annoté depuis les sources pour évaluer la justesse des dépendances. |
| [57](https://github.com/Antoine310/scientist_parseur/pull/57) | Analyse | Prouver une valeur d’indice élaborée avant de la remplacer par une position fixe. |
| [58](https://github.com/Antoine310/scientist_parseur/pull/58) | Analyse | Rattacher le résultat d’une fonction simple à ses arguments. Refuser les corps hors périmètre. |
| [59](https://github.com/Antoine310/scientist_parseur/pull/59) | Analyse | Dérouler seulement les boucles statiques admises et signaler les plafonds. |
| [60](https://github.com/Antoine310/scientist_parseur/pull/60) | Analyse | Distinguer coordonnées packed et unpacked pour les accès aux tableaux. |
| [61](https://github.com/Antoine310/scientist_parseur/pull/61) | Analyse | Valider le calcul des bornes paramétrées et les constantes de tableaux. |
| [62](https://github.com/Antoine310/scientist_parseur/pull/62) | Contrôle | Exposer les troncatures et les limites d’admission. Conserver les gros designs dans le dénominateur. |
| [63](https://github.com/Antoine310/scientist_parseur/pull/63) | Banc | Comparer six unités CV32E40P sur une révision commune. Famille déjà connue à exclure des cas inédits. |
| [64](https://github.com/Antoine310/scientist_parseur/pull/64) | Banc | Comparer unité seule et étage d’exécution intégré sans doubler les familles. |
| [65](https://github.com/Antoine310/scientist_parseur/pull/65) | Banc | Réutiliser l’élaboration du cœur entier pour tester les limites de mémoire et de couverture. |
| [66](https://github.com/Antoine310/scientist_parseur/pull/66) | Documentation | Croiser le registre de dette versionné avec les PR plus récentes avant d’ouvrir un nouveau chantier. |
| [67](https://github.com/Antoine310/scientist_parseur/pull/67) | Contrôle | Identifier les affectations partielles du cœur et les limites responsables. |
| [68](https://github.com/Antoine310/scientist_parseur/pull/68) | Contrôle | Comparer deux budgets de lignes à AST inchangé. |
| [69](https://github.com/Antoine310/scientist_parseur/pull/69) | Analyse | Vérifier les correspondances de positions après conversion de largeur. |
| [70](https://github.com/Antoine310/scientist_parseur/pull/70) | Analyse | Vérifier la taille élaborée des littéraux et les extensions des affectations. |
| [71](https://github.com/Antoine310/scientist_parseur/pull/71) | Analyse | Reconstituer la position d’un élément dans un tableau packed multidimensionnel. |
| [72](https://github.com/Antoine310/scientist_parseur/pull/72) | Analyse | Identifier les opérandes qui peuvent influencer un bit. Une dépendance possible ne prouve pas une influence effective. |
| [73](https://github.com/Antoine310/scientist_parseur/pull/73) | Priorité | Séparer les bits de données des sélecteurs de mux et conserver chaque chemin, même en cas de donnée commune. |
| [74](https://github.com/Antoine310/scientist_parseur/pull/74) | Priorité | Conserver les indices variables et leurs sources de contrôle au lieu de choisir une seule adresse. |
| [75](https://github.com/Antoine310/scientist_parseur/pull/75) | Analyse | Récupérer les sélecteurs constants lorsqu’une résolution lexicale bornée est sûre. |
| [76](https://github.com/Antoine310/scientist_parseur/pull/76) | Analyse | Utiliser les types importés pour prouver les positions des champs et des énumérations. |
| [77](https://github.com/Antoine310/scientist_parseur/pull/77) | Outillage | Reprendre le regroupement des validations pour éviter les duplications de CI. |
| [78](https://github.com/Antoine310/scientist_parseur/pull/78) | Analyse | Recenser les structures et retrouver les tranches issues de concaténations directes. |
| [79](https://github.com/Antoine310/scientist_parseur/pull/79) | Analyse | Localiser les champs d’une structure packed définie dans un paquet. |
| [80](https://github.com/Antoine310/scientist_parseur/pull/80) | Analyse | Associer sélections fixes et littéraux binaires aux positions du champ écrit. |
| [81](https://github.com/Antoine310/scientist_parseur/pull/81) | Analyse | Résoudre les écritures de constantes enum dans un champ packed. |
| [82](https://github.com/Antoine310/scientist_parseur/pull/82) | Analyse | Repérer les champs multidimensionnels locaux avec leurs coordonnées. |
| [83](https://github.com/Antoine310/scientist_parseur/pull/83) | Contrôle | Séparer les références logiques aux champs des correspondances de bits incomplètes. |
| [84](https://github.com/Antoine310/scientist_parseur/pull/84) | Analyse | Retrouver les écritures non bloquantes de champs et les positions des littéraux concaténés. |
| [85](https://github.com/Antoine310/scientist_parseur/pull/85) | Analyse | Résoudre les branches constantes d’une concaténation selon la configuration active. |
| [86](https://github.com/Antoine310/scientist_parseur/pull/86) | Intégration | Conserver les résultats détaillés des analyses de champs dans un format commun. |
| [87](https://github.com/Antoine310/scientist_parseur/pull/87) | Contrôle | Rattacher un fait à l’occurrence exacte dans l’AST, même si deux expressions se ressemblent. |
| [88](https://github.com/Antoine310/scientist_parseur/pull/88) | Interface | Tester l’activation facultative des positions de champs sans changer le graphe par défaut. |
| [89](https://github.com/Antoine310/scientist_parseur/pull/89) | Interface | Distinguer les valeurs constantes et les simples références logiques de champs. |
| [90](https://github.com/Antoine310/scientist_parseur/pull/90) | Interface | Exposer les écritures non bloquantes locales sans en faire l’état suivant global. |
| [91](https://github.com/Antoine310/scientist_parseur/pull/91) | Contrôle | Comparer les graphes avec et sans champs en conservant la même élaboration. |
| [92](https://github.com/Antoine310/scientist_parseur/pull/92) | Outillage | Mutualiser les inventaires coûteux et vérifier l’identité des sorties après optimisation. |
| [93](https://github.com/Antoine310/scientist_parseur/pull/93) | Interface | Interroger depuis la CLI les faits relatifs à un champ précis. |
| [94](https://github.com/Antoine310/scientist_parseur/pull/94) | Interface | Réutiliser les requêtes de champs via le serveur en lecture seule. |
| [95](https://github.com/Antoine310/scientist_parseur/pull/95) | Contrôle | Relier les affectations incomplètes à leur syntaxe exacte dans les données historiques. |
| [96](https://github.com/Antoine310/scientist_parseur/pull/96) | Spécialisé | Modéliser les retenues de l’addition modulaire. Ne pas traiter chaque bit comme indépendant. |
| [97](https://github.com/Antoine310/scientist_parseur/pull/97) | Spécialisé | Vérifier les additions de popcount avec extension nulle et paramètres locaux. |
| [98](https://github.com/Antoine310/scientist_parseur/pull/98) | Spécialisé | Contrôler les incréments et l’alignement des adresses de prélecture. |
| [99](https://github.com/Antoine310/scientist_parseur/pull/99) | Spécialisé | Tester les emprunts et décalages masqués sur les formes reconnues. |
| [100](https://github.com/Antoine310/scientist_parseur/pull/100) | Spécialisé | Recenser les dépendances des égalités et inégalités directes. |
| [101](https://github.com/Antoine310/scientist_parseur/pull/101) | Spécialisé | Examiner les comparaisons signées à coordonnées partagées. |
| [102](https://github.com/Antoine310/scientist_parseur/pull/102) | Priorité | Construire un décompte indépendant des affectations manquantes avant de réduire une vue. |
| [103](https://github.com/Antoine310/scientist_parseur/pull/103) | Contrôle | Conserver la version du recensement des sélections et la projection historique comparable. |
| [104](https://github.com/Antoine310/scientist_parseur/pull/104) | Interface | Rendre interrogeables les sélections recensées et les refus. |
| [105](https://github.com/Antoine310/scientist_parseur/pull/105) | Contrôle | Vérifier les exclusions du parcours AST historique sur les processus non couverts. |
| [106](https://github.com/Antoine310/scientist_parseur/pull/106) | Spécialisé | Cartographier les cibles scalaires concaténées d’une écriture non bloquante. |
| [107](https://github.com/Antoine310/scientist_parseur/pull/107) | Contrôle | Expliquer le recouvrement entre refus sur CSR et analyses de champs. |
| [108](https://github.com/Antoine310/scientist_parseur/pull/108) | Spécialisé | Relier une sélection fixe générée à l’instance qui reçoit l’écriture. |
| [109](https://github.com/Antoine310/scientist_parseur/pull/109) | Spécialisé | Gérer les destinations vectorielles concaténées d’une écriture non bloquante. |
| [110](https://github.com/Antoine310/scientist_parseur/pull/110) | Spécialisé | Distinguer une initialisation explicite à zéro d’un reset ou d’une constante permanente. |
| [111](https://github.com/Antoine310/scientist_parseur/pull/111) | Spécialisé | Analyser les réductions et opérateurs logiques dont les sources ne sont lues qu’une fois. |
| [112](https://github.com/Antoine310/scientist_parseur/pull/112) | Spécialisé | Cartographier les bits sources et le remplissage des décalages non signés admis. |
| [113](https://github.com/Antoine310/scientist_parseur/pull/113) | Spécialisé | Contrôler la propagation du signe sur décalage arithmétique à droite. |
| [114](https://github.com/Antoine310/scientist_parseur/pull/114) | Spécialisé | Vérifier la largeur complète et le signe des produits avant toute simplification. |
| [115](https://github.com/Antoine310/scientist_parseur/pull/115) | Spécialisé | Qualifier les conversions de constantes et les indices locaux non signés. |
| [116](https://github.com/Antoine310/scientist_parseur/pull/116) | Spécialisé | Tracer les conversions intégrales dynamiques occurrence par occurrence. |
| [117](https://github.com/Antoine310/scientist_parseur/pull/117) | Spécialisé | Contrôler les conversions enum et les casts binaires bornés des CSR. |
| [118](https://github.com/Antoine310/scientist_parseur/pull/118) | Spécialisé | Tester la distinction bit et logic lorsque des valeurs inconnues sont possibles. |
| [119](https://github.com/Antoine310/scientist_parseur/pull/119) | Spécialisé | Composer l’égalité et le multiplexage avec zéro dans un décodeur local. |
| [120](https://github.com/Antoine310/scientist_parseur/pull/120) | Spécialisé | Conserver arithmétique des adresses et autorisation d’écriture des CSR. |
| [121](https://github.com/Antoine310/scientist_parseur/pull/121) | Spécialisé | Associer les bits sélectionnés et les constantes d’une concaténation à leurs voies. |
| [122](https://github.com/Antoine310/scientist_parseur/pull/122) | Spécialisé | Remonter les paramètres élaborés entre instances avant de spécialiser une sélection de mot. |
| [123](https://github.com/Antoine310/scientist_parseur/pull/123) | Spécialisé | Valider les bornes locales d’une tranche avant de composer des coordonnées. |
| [124](https://github.com/Antoine310/scientist_parseur/pull/124) | Spécialisé | Résoudre un mux de concaténations préfixées de zéros sous égalité de paramètres. |
| [125](https://github.com/Antoine310/scientist_parseur/pull/125) | Spécialisé | Calculer les bornes par arithmétique locale lorsqu’elles sont exactes et bornées. |
| [126](https://github.com/Antoine310/scientist_parseur/pull/126) | Priorité | Contrôler les identités de processus et rendre visibles leurs omissions. |
| [127](https://github.com/Antoine310/scientist_parseur/pull/127) | Analyse | Distinguer les instances de blocs generate nommés par leurs chemins qualifiés. |
| [128](https://github.com/Antoine310/scientist_parseur/pull/128) | Analyse | Partager la préparation des occurrences avant de composer des contrôles scalaires. |
| [129](https://github.com/Antoine310/scientist_parseur/pull/129) | Analyse | Découper les lectures de bits conditionnelles et les sélections packed prises en charge. |
| [130](https://github.com/Antoine310/scientist_parseur/pull/130) | Priorité | Construire une table de maintien, reset et priorité locale pour un mot packed. Prouver séparément les pilotes globaux. |
| [131](https://github.com/Antoine310/scientist_parseur/pull/131) | Priorité | Interroger les faits locaux par cible sur un instantané. Vérifier sa provenance et sa couverture. |
| [132](https://github.com/Antoine310/scientist_parseur/pull/132) | Priorité | Séparer les faits caractérisés des pistes exploratoires à un saut. Comparer les modes avec une même question. |
| [133](https://github.com/Antoine310/scientist_parseur/pull/133) | Spécialisé | Retrouver les deux mots candidats d’un mux commandé par une enum. |
| [134](https://github.com/Antoine310/scientist_parseur/pull/134) | Spécialisé | Vérifier que $high vise la bonne déclaration et la bonne dimension. |
| [135](https://github.com/Antoine310/scientist_parseur/pull/135) | Spécialisé | Conserver le caractère signé des mots choisis par le multiplexeur. |
| [136](https://github.com/Antoine310/scientist_parseur/pull/136) | Contrôle | Comparer le recensement des cas résiduels de l’ALU sur une élaboration commune. |
| [137](https://github.com/Antoine310/scientist_parseur/pull/137) | Spécialisé | Deux banques de 32 mots de 32 bits et adresse de 6 bits. Réutiliser la cartographie, vérifier les autres géométries. |
| [138](https://github.com/Antoine310/scientist_parseur/pull/138) | Spécialisé | Relier les copies de bits procédurales à leur chemin de contrôle local. |
| [139](https://github.com/Antoine310/scientist_parseur/pull/139) | Spécialisé | Vérifier les constantes de paquet préfixées de zéros dans un mux. |
| [140](https://github.com/Antoine310/scientist_parseur/pull/140) | Spécialisé | Repérer les copies indexées générées à un événement donné. |
| [141](https://github.com/Antoine310/scientist_parseur/pull/141) | Spécialisé | Tester les mux de mots masqués et les copies signées de même largeur. |
| [142](https://github.com/Antoine310/scientist_parseur/pull/142) | Spécialisé | Vérifier quatre formes de lecture CSR et de conversion enum sur leurs conditions d’admission. |
| [143](https://github.com/Antoine310/scientist_parseur/pull/143) | Spécialisé | Vérifier trois formes de contrôle CSR avec des cas refusés proches. |
| [144](https://github.com/Antoine310/scientist_parseur/pull/144) | Spécialisé | Lecture de deux mots de 32 bits. L’occupation, le retrait et le contournement d’une FIFO générale restent à modéliser. |
| [145](https://github.com/Antoine310/scientist_parseur/pull/145) | Contrôle | Réutiliser le bilan des cas résiduels historiques pour distinguer couverture locale et couverture du cœur. |
| [146](https://github.com/Antoine310/scientist_parseur/pull/146) | Contrôle | Retrouver la syntaxe des omissions dans les captures du cœur réel. |
| [147](https://github.com/Antoine310/scientist_parseur/pull/147) | Spécialisé | Analyser localement une condition de mux enum en dehors de la capture initiale. |
| [148](https://github.com/Antoine310/scientist_parseur/pull/148) | Spécialisé | Vérifier les conversions de signe sur une sélection non capturée. |
| [149](https://github.com/Antoine310/scientist_parseur/pull/149) | Spécialisé | Préserver le signe d’une tranche décalée arithmétiquement hors capture. Tester avec le bit de signe actif. |
