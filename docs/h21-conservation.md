# H21 · Audit de conservation du RTL

## Contrat préalable

Départ [#560](https://github.com/Antoine310/scientist_parseur/pull/560#issuecomment-7870455873),
`b6d081e135e9d62f101eed1ae3c873d2158abb5b`. [Plan H21–H28](roadmap-objectifs-8-9.md).
Question RQ1. Quand une règle manque, quelle information a néanmoins
été repérée, reliée aux sources ou conservée dans un instantané ?

1. [CV32E40P](rq1-lot4-373.md) et [CVA6 RV64](rq1-lot5-379.md),
   configurations inchangées. Figer les 28 et 232 fichiers de la
   configuration, les 69 273 et 452 547 positions lexicales avant
   prétraitement, puis les 23 145 et 273 155 visites de 27 et 29
   familles. Vérifier indépendamment les populations sur le top élaboré.
   Garder visibles les sortes de nœuds sans famille dédiée.
2. Contrôler les statuts historiques par clé de configuration, population,
   instance et ordinal. Mesurer la possibilité de relire une séquence de
   tokens ou un élément isolé à partir du RTL. Distinguer les empreintes,
   les coordonnées, le contenu et la sémantique. Dédupliquer les positions
   physiques par fichier, jamais les occurrences élaborées.
3. Examiner l'[instantané #401](rq1-lot6l-399.md) et ses limites propres.
   Rapprocher tous les processus, leurs écritures et les résultats de H20.
   La vue #401 cible les affectations et les accès membres. Une famille
   hors contrat de cette vue peut être traitée par une autre.
4. Vérifications négatives obligatoires. Détecter retrait, duplication,
   permutation d'identités à effectifs constants, altération de contenu,
   mauvaise configuration et refus transformé en succès. Toute divergence
   doit rester visible. Aucun retrait d'une population.

Les chiffres exploratoires précédents sur les always_comb constituent
des attentes rétrospectives. CV32E40P 66 blocs, 65 concordances de texte,
18 règles compilées. CVA6 362 blocs, 360 concordances, cinq règles.
Sur 5 692 écritures liées à ces blocs RV64, le relevé précédent comptait
46 refus, 23 affectations composées et 23 origines d'opérandes. Les
recalculer depuis les rapports et les sources sans lire ce relevé.
Une compilation n'accorde aucun crédit d'équivalence fonctionnelle.

Ne pas diviser des visites par des tokens. Les fichiers contiennent des
déclarations partagées, macros et variantes non instanciées. Une plage
englobante ne valide pas ses sous-expressions. Une position sans reçu
ne démontre aucune perte. Aucune note globale. Le frontal commun slang,
les packages, les dépendances transitives, les omissions hors taxonomie
et les chemins historiques RQ1-LOC-01 restent des limites explicites.

## Référence avant rapprochement

[Parcours du top](../scripts/h21_reference.py) sans l'émetteur de sites
par corps. Pour chaque famille et position, recompter les multiplicités,
y compris sans ancre. Vérifier les instances par chemin et module, les
contrôles de génération additionnels et les sortes de nœuds avant filtrage.
Même frontal, mêmes familles et même définition des branches exclues que
#379. Ce recoupement ne valide pas le frontal. Le multiensemble ne peut
pas distinguer deux occurrences de même famille et position. La vérification
par clé du second passage reste nécessaire.

Élaboration locale avec pyslang 12.1.0, nanobind-backend 1.0.0, Python
3.11.18. Populations et fichiers attendus retrouvés. SHA-256 canoniques
de la référence complète, incluant la lecture des fichiers physiques.

- CV32E40P `89b52ed99229dfa00638c9dfbf6e89c81a6d6246dcaa242ba3c1683e2ce0897d`
- CVA6 RV64 `925d6313d41e8792a1e206cd6b10dab98ea51f20fca08508fa253203c86dfaab`
