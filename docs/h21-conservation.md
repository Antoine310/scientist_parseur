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

## Rapprochement de toutes les familles

Référence 7c20c6d. Le [lecteur](../scripts/h21_audit.py) fige les
contenus canoniques de 27 archives de la [CI #560](https://github.com/Antoine310/scientist_parseur/actions/runs/50508331772).
Seule l'empreinte locale du chemin du checkout est retirée du recensement
portable. Les fichiers sources, leurs empreintes, les configurations et
populations restent contrôlés. Rejouer l'élaboration par corps, vérifier les
clés et recalculer les bilans #387, #394, #398 et le bilan de livraison.

Le [rapprochement](../rtlprep/native_conservation.py) ajoute à chaque clé son
statut historique, sa classe d'ancrage et le contrôle lexical disponible
dans les vues retenues. `none` signifie sans reçu de cette forme. Par exemple,
une conversion de largeur peut avoir des positions binaires qualifiées sans
avoir de plage physique autonome. Le statut historique reste accessible.
Les 17 et 41 sortes de nœuds sans famille dédiée incluent les littéraux et
références nommées. Ils peuvent se trouver dans les expressions parentes.
Leurs effectifs restent dans `outside_family`, hors de la somme des sites.

| Positions physiques distinctes | CV32E40P | CVA6 RV64 |
|---|---:|---:|
| Fichiers vérifiés | 28 | 232 |
| Tokens avant prétraitement | 69 273 | 452 547 |
| Dans une plage dont la séquence a été relue | 38 772 | 143 063 |
| Opérateur ou élément de nom vérifié | 3 706 | 24 402 |
| Union dédupliquée des deux précédentes | 40 601 | 150 404 |
| Seulement une ancre de départ | 940 | 3 903 |
| Sans ces trois témoins | 27 732 | 298 240 |

Les trois dernières lignes partitionnent chaque fichier. Une seule
position source peut servir dans de nombreuses instances. Le champ
`files[].mask` associe dans l'ordre du lexer un chiffre à chaque token.
Additionner 1 pour une plage (affectations, branches, processus,
événements, assertions ou constructions), 2 pour un opérateur ou
élément de nom (point compris), 4 pour une ancre. Les recouvrements
sont explicites. Un zéro peut concerner un délimiteur, une branche
inactive, une déclaration de package ou une information sans reçu dans
ces vues. Il ne qualifie pas une omission. Les blancs, commentaires
et l'ordre des octets ne sont pas reconstruits par ces masques.

Les lignes de `rows` sont ordonnées par instance et ordinal, les colonnes
figurent dans `columns`. Les empreintes de partitions sont calculées
sur les clés et pas uniquement les effectifs. Les 27 et 29 familles
retrouvent leurs effectifs et statuts à l'identique. Aucun crédit global
de fidélité. Par exemple un corps vérifié comme texte ne valide ni ses
priorités ni l'accès à ses instructions dans une réponse MCP.

### Rejeu

Python 3.11, extras dev et hierarchy. Utiliser les corpus officiels
[CV32E40P](rq1-lot4-373.md) et [CVA6](cva6-core-filelist-import.md).
Extraire chaque archive dans RAPPORTS en conservant le nom sans le
préfixe `rtlprep-`, par exemple `rq-native-census/cva6-rv64.json`.
La constante REPORTS du lecteur fixe la liste exacte des 27 noms.
Le budget conseillé est de 240 secondes par commande de mesure.
Les sorties doivent être neuves.

```sh
python -m scripts.h21_reference RAPPORTS CV32 cv32e40p ref-cv.json
python -m scripts.h21_reference RAPPORTS CVA6 cva6-rv64 ref-rv.json
python -m scripts.h21_audit RAPPORTS CV32 cv32e40p cv.json
python -m scripts.h21_audit RAPPORTS CVA6 cva6-rv64 rv.json
python -m pytest -q tests/test_h21_audit.py
```

Le calcul complet inclut la référence. Les deux premières commandes
servent à l'inspecter seule. 24 tests ciblés réussis, avec copies,
branche inactive et mutations. SHA-256 des deux résultats complets.

- CV32E40P `cfb29e633b20d36e242eaea31cb66244dc6ab61049bad4ab4ceb345d02303b15`
- CVA6 RV64 `556316376a965c3e2de6922fc779106ec5160e82622aeefbadc9696fe4ebead9`

## Contrat de contrôle de l'instantané et des processus

Après #561, 6cfc94a. Avant la mesure, retenir trois unités séparées.

1. Toutes les clés affectation et accès membre de l'instantané #401,
   refus inclus. Vérifier les listes exactes de tokens gauche, opérateur,
   droite contre la syntaxe élaborée des sources originales. Comparer
   séparément les expansions de macros. Vérifier identité du membre,
   ancre d'usage et déclaration. Les noms ne prouvent pas les valeurs.
   Refuser une clé déplacée, même si les tokens semblent plausibles.
2. Tous les processus des deux populations H20. Relire le type, y compris
   sans concordance physique complète, le nombre d'écritures et leur
   rattachement. Recouper les clés compilées à partir des témoins publiés
   avant ce contrôle. Garder les refus, les statuts hors cible et les
   deux anciennes compilations sans oracle dédié. Ne pas substituer
   FixedRead au compilateur figé.
3. Seulement pour les always_comb à texte intégral vérifié, comparer
   les positions de tokens de chaque bloc avec l'union des séquences
   d'affectation physiques qui lui sont liées dans #401. Compter à part
   les mots de contrôle if, else, case, casez, casex, for et le signe ?.
   Une position est incluse seulement si l'exacte séquence livrée est
   présente à cet endroit. Pondération par occurrence d'instance,
   recouvrements dédupliqués dans chaque bloc. Exclure explicitement
   les trois divergences de texte de cette seule mesure.

Cet instantané fournit une base de consultation spécialisée. Les gardes
récupérables par [H19](h19-controle.md), les autres vues de RTLPrep,
la livraison dans un message réel et la possibilité d'inférer le
comportement restent des questions distinctes. Ne jamais présenter le
complément des positions d'affectation comme une perte de toute la chaîne.

### Complément diagnostique décidé après inspection

Contrat 2424ca7. Première comparaison des 4 211 et 32 035 fiches #401
réussie localement, refus explicites inclus. Les positions manquantes
dans la comparaison stricte des trois blocs sont concentrées dans des
littéraux. Tester l'hypothèse d'un découpage différent par égalité exacte
des positions et des octets occupés par les tokens pour chaque bloc.
Refuser les chevauchements, mutations de texte, glissements, trous et
changements de fichier. Aucun assouplissement du statut historique
`different_token_stream`. Même un accord des octets ne certifie ni les
frontières de tokens, ni leur interprétation, ni la reconstruction de
l'ensemble du fichier avec commentaires et espaces.

## Résultats de l'instantané #401

[Contrôle indépendant des champs](../rtlprep/snapshot_conservation.py).
Élaborer à nouveau le RTL avec le frontal épinglé, comparer les trois
champs d'affectation séparément à la syntaxe et les écritures physiques
à leur intervalle lexical. Les expansions sont comparées à la syntaxe
élaborée et reliées au reçu de macro. Pour un membre, vérifier aussi
l'usage et la déclaration, y compris l'appel de macro s'il existe. Les
refus restent dans le dénominateur. Leur motif est confronté au rapport
source, sans conclure que toute autre restitution serait impossible.

| Clés de l'instantané | CV32E40P | CVA6 RV64 |
|---|---:|---:|
| Affectation physique avec deux opérandes et opérateur | 3 800 | 19 644 |
| Affectation issue d'une expansion | 0 | 278 |
| Affectation refusée | 369 | 1 849 |
| Accès membre avec nom et coordonnées | 42 | 10 264 |
| Dont déclaration issue de macro | 0 | 123 |
| Total des clés sans double comptage | 4 211 | 32 035 |

[Recalcul H20](../scripts/h21_snapshot.py) sur tous les processus, à
identités constantes. Contrôler la liste des sites compilés contre les
témoins historiques. Les lignes `witness` indiquent la portée des travaux
antérieurs. Aucun nouveau résultat SAT dans H21. Les deux règles ALU et
IF du CV32E40P restent sans oracle dédié. Les statuts hors cible
restent dans le résultat pour les 61 et 800 autres processus.

| always_comb | Occurrences | Séquence physique concordante | Règles compilées | Écritures physiques sur écritures liées |
|---|---:|---:|---:|---:|
| CV32E40P | 66 | 65 | 18 | 2 328 / 2 328 |
| CVA6 développement | 14 | 14 | 2 | 190 / 191 |
| CVA6 transfert | 348 | 346 | 3 | 5 456 / 5 501 |
| CVA6 ensemble | 362 | 360 | 5 | 5 646 / 5 692 |

Dans le transfert, 343 des 345 refus de règle ont une séquence physique
concordante. Les 46 refus d'écriture sur l'ensemble combinatoire RV64
se répartissent bien entre 23 affectations composées et 23 désaccords
d'origine d'opérande. L'identité de la population n'implique pas que
les messages livrés à un agent contiennent le bloc entier.

### Trois divergences de découpage

Les octets couverts par les tokens sont identiques, positions comprises,
dans ces trois blocs. L'écart porte sur 14 débuts de tokens physiques
supplémentaires. Exemples de littéraux concernés, `5'b001??`, `8'h7b`
et `5'h1C`. Les décomptes stricts 65 et 360 sont inchangés.

| Fichier et lignes | Tokens du lexer brut | Tokens de la syntaxe | Octets couverts concordants |
|---|---:|---:|---:|
| CV32E40P rtl/cv32e40p_decoder.sv 198–2994 | 14 339 | 14 333 | 51 366 |
| CVA6 core/csr_regfile.sv 2536–2644 | 911 | 907 | 3 719 |
| CVA6 core/decoder.sv 175–1770 | 11 121 | 11 117 | 36 581 |

### Contenu des seules affectations physiques

Sur les 425 blocs au texte strictement concordant, compter une position
une fois par instance et par bloc même en présence de chevauchements.

| Tokens présents dans les écritures / dans les blocs | CV32E40P | CVA6 RV64 |
|---|---:|---:|
| Ensemble des positions | 8 634 / 14 906 | 45 014 / 88 728 |
| if | 0 / 254 | 0 / 1 678 |
| else | 0 / 143 | 0 / 727 |
| case | 0 / 80 | 0 / 119 |
| for | 0 / 0 | 0 / 259 |
| Point d'interrogation | 61 / 61 | 329 / 342 |

Les positions lexicales n'ont pas toutes la même valeur informative.
Un point d'interrogation est compté comme token exact, sans inférence
sur son rôle. Les champs d'affectation seuls ne transmettent pas les
mots-clés de sélection procédurale ci-dessus. Certains contrôles sont
disponibles séparément sur demande. Vérifier cette distinction sur
l'ensemble des instances avant de prioriser les lacunes H22.

```sh
python -m scripts.h21_snapshot RAPPORTS CV32 cv32e40p details-cv.json
python -m scripts.h21_snapshot RAPPORTS CVA6 cva6-rv64 details-rv.json
python -m pytest -q tests/test_h21_snapshot.py
```

52 tests ciblés réussis. Première suite locale avec slang 12.1.0,
5 083 réussis, 14 ignorés faute de Verilator et de corpus aux chemins
optionnels. SHA-256 des fichiers de détail.

- CV32E40P `193de27bdc683cbc7347f7612f4d87450eedd88b4f1f1c715d7ce666292b31c9`
- CVA6 RV64 `a93b8540b578e41054944adfd1d49502f05ffc60cac179728ba1bb201ce02aff`

## Contrat de retour aux sources sur demande

Après #562 9cb2eef. Pour éviter de confondre absence dans les opérandes
et perte pour le système, réutiliser [H19](h19-controle.md) sans modifier
ses limites. Le [parcours lexical ascendant](../scripts/h21_ancestry.py)
sur toutes les instances retrouve ses empreintes de développement.
Il part de chaque écriture physique et remonte les alternatives jusqu'au
processus, indépendamment du parcours descendant du moteur.

- CV32E40P, 3 800 écritures physiques, dont 2 328 always_comb.
  `53aa6755660f4786cc672ef751342201dd9c89b8f51bc6c9bb15af7ef401d12f`.
- CVA6 RV64, 19 644 écritures physiques, dont 5 646 always_comb.
  `8ffefdae4dda0501974228cb52f5bbcade2dc53d1860c9d5a941beee8719c088`.
  Conserver à part les 298 ascendances non résolues, sans les attribuer
  par défaut aux blocs combinatoires.

Sur tous les processus, séparer contrôles restitués, chemins incomplets,
écritures refusées et expansions. Réconcilier aussi le complément sans
processus lié. Pour créditer un retour, exiger l'accord sur le processus,
l'ordre de chaque branche et son repère physique. Vérifier les octets
d'en-tête et les étiquettes de case renvoyés par la consultation.
Distinguer une écriture sans condition imbriquée d'une écriture gardée.
Ne créditer un bloc au titre de ses chemins que si **toutes** ses
écritures, au moins une, satisfont le contrat. Aucun crédit de priorité,
d'exécution ou d'autonomie sans le RTL. Le serveur MCP, le coût d'accès
et la transmission au modèle restent hors de ce contrôle.

## Résultat du retour aux contrôles

[Audit de consultation](../scripts/h21_controls.py). Référence 2d6790a.
Une requête groupée par instance porte sur toutes ses affectations.
Pour chaque chemin admis, comparer le processus, les coordonnées et
la succession des alternatives aux ancêtres lexicaux. Relire dans
les sources épinglées le texte renvoyé des en-têtes et étiquettes.
Le champ `queries` scelle chaque réponse. Les états et motifs par clé
figurent dans `rows` sous la forme instance, ordinal, état, motif.
Les lignes de `blocks` donnent instance, ordinal, type et bilan.

| always_comb | CV32E40P | CVA6 RV64 |
|---|---:|---:|
| Écritures avec contrôle imbriqué vérifié | 2 098 | 4 086 |
| Écritures reliées au seul en-tête du processus | 230 | 1 130 |
| Chemins partiels sur écriture physique | 0 | 430 |
| Écritures refusées par #401 | 0 | 46 |
| Total des écritures liées | 2 328 | 5 692 |
| Blocs dont toutes les écritures passent | 66 / 66 | 303 / 362 |
| Dont blocs sans règle compilée H20 | 48 | 298 |

Sur RV64, 5 216 sur 5 692 écritures combinatoires (91,64 %) ont donc
un chemin vérifié, et 303 sur 362 blocs (83,70 %) satisfont le critère
plus strict portant sur toutes leurs écritures. Les 59 occurrences de
blocs incomplètes commencent à 27 positions physiques distinctes.
Le nombre de positions ne remplace pas le nombre d'instances.

Sur les 430 chemins partiels, la première limite rapportée concerne
une assertion immédiate pour 408 écritures, un break pour 19, et
l'origine du contrôle pour trois. Le parcours H19 applique une limite
à tout le processus lorsqu'il rencontre une instruction non prise en
charge. Les 408 écritures ne correspondent donc ni à 408 assertions
distinctes ni à 408 dépendances démontrées envers ces assertions.
Les 46 refus d'affectation restent à part. Les 298 blocs combinatoires
sans règle mais avec tous les chemins vérifiés sont distincts des
298 écritures sans ascendance résolue du tableau suivant.

| Contrôle des affectations de toute la configuration | CV32E40P | CVA6 RV64 |
|---|---:|---:|
| Liées, chemin avec ou sans condition imbriquée | 2 758 | 7 775 |
| Liées, partielles | 0 | 438 |
| Liées, issues d'expansion | 0 | 278 |
| Liées, refusées | 0 | 459 |
| Non liées, continues | 1 042 | 11 133 |
| Non liées, ascendances non résolues | 0 | 298 |
| Non liées, refusées | 369 | 1 390 |
| Total | 4 169 | 21 771 |

**Conclusion.** La faible proportion de règles compilées ne permet
pas d'estimer la conservation du RTL. Les résultats distinguent ce
qui est présent dans #401, l'accès supplémentaire aux contrôles avec
le RTL et la compilation de règles. Un chemin vérifié ne garantit pas
la transmission des déclarations, l'exclusivité des branches, l'ordre
effectif des mises à jour ou le comportement temporel. Un bloc sans
écriture liée reste `empty`, jamais validé par défaut. Aucune
extrapolation aux autres configurations ou aux nœuds non classés.

### Rejeu et état des validations

```sh
python -m scripts.h21_controls RAPPORTS CV32 cv32e40p details-cv.json controle-cv.json
python -m scripts.h21_controls RAPPORTS CVA6 cva6-rv64 details-rv.json controle-rv.json
python -m pytest -q tests/test_h21_controls.py
```

Entrées de détail produites par h21_snapshot et vérifiées avant lecture.
SHA-256 des résultats de consultation.

- CV32E40P `2b89f65d3fb779de9a851aa79d8c731e581efd51b730da7fbbd677561fa48805`
- CVA6 RV64 `5f5b993c65f1ff23fc57162d50a5f6bb4252c7113a58128289fb43c7291192fb`

Après récupération des corpus optionnels, quatre tests XML ont échoué
avec le Verilator 5.055 de développement fourni par OSS CAD Suite du
18 novembre 2026. L'option `--xml-only` est rejetée. 5 093 autres tests
réussis lors de cette tentative. Reprise avec la version 5.040 des jobs
CI correspondants, sans modification de test. 31 tests d'intégration
slang puis 76 tests H19–H21 ciblés réussis. Suite finale locale,
**5 101 réussis, aucun ignoré**. Les effectifs de ces exécutions ne
s'ajoutent pas. Les certificats pré-fusion figurent sur les PR une
fois leurs contrôles terminés. Aucune campagne LLM, nouvelle simulation
CPU ou preuve globale de comportement pour cet audit de conservation.

### Point de reprise H22

Suivre séparément les champs, les constructions non classées, les
zones sans reçu physique et les contextes partiels. Commencer par
les 27 origines de blocs incomplets, les 46 refus d'affectation et
les contrôles englobants. Ne corriger les cas qu'après identification
des pertes ou des limitations du contrôle. Garder les anciennes
populations et les trois divergences strictes. Traiter aussi les
autres familles, déclarations, connexions, macros et packages. La
reconstruction autonome et les messages effectifs restent à tester
en H24 et H25.
