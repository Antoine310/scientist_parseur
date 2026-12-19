# H20 · De la couverture des processus à la comparaison contrôlée

## Référence avant mesure

Base [#557](https://github.com/Antoine310/scientist_parseur/pull/557#issuecomment-7868524055).
Conserver les périmètres H19. [Inventaire](../scripts/h20_reference.py)
indépendant du compilateur par identifiant de configuration, population,
instance et ordinal natif. Frontal commun slang 12.1.0. Les occurrences
d'instances distinctes restent distinctes, même à texte identique.

| Périmètre | Processus | always_comb | avec case | avec for | avec for imbriqué |
| --- | ---: | ---: | ---: | ---: | ---: |
| CVA6 RV64, trois instances | 49 | 14 | 4 | 8 | 0 |
| CV32E40P, cœur | 127 | 66 | 52 | 0 | 0 |

Les familles peuvent se recouvrir. Conserver les 96 autres processus hors
du compilateur combinatoire, y compris les 29 Always de CVA6. Pour chaque
always_comb, comparer les écritures trouvées à la visite indépendante du
corps, enregistrer la règle ou le premier obstacle. Ne pas appeler ce taux
une mesure de fidélité. Chaque nouvelle admission devra être confrontée
à un oracle local. Les refus, les mesures H18 et la réserve du lot 7
restent distincts.

Ensuite étendre la grammaire sur les obstacles observés. En l'absence de
boucle imbriquée dans ces deux sous-ensembles, tester ce transfert à part.
Enfin préparer des questions indépendantes avec des témoins brut, ciblé
et structuré, sans inférence ni consultation du corrigé par l'extracteur.

## Mesure H19 avant extension

Référence 62697da. Les 14 processus combinatoires CVA6 donnent deux
règles et douze refus. Les 66 du CV32E40P donnent trois règles et 63
refus. Les cinq compilations sont des candidats. Trois correspondent aux
témoins réels vérifiés en H19. Les deux autres, ALU L338 et IF L212,
n'ont pas reçu cette validation. Les 96 processus hors cible restent
dans le bilan et les 460 refus d'affectations H19 restent séparés.

Le premier obstacle est un case dans 49 refus sur 75 (3 et 46).
Les autres incluent cibles partielles, indices, conversions, expressions,
écritures ambiguës, processus incomplets et défaut non établi. Ce
classement s'arrête à la première limite, sans prétendre recenser les
obstacles masqués. Les 56 processus avec case incluent sept processus
dont le premier obstacle est ailleurs.

Rejouer les deux mesures avec les cinq archives et les sources épinglées
de [H19](h19-controle.md), dans des fichiers de sortie neufs.

```sh
python -m scripts.h20_inventory RAPPORTS CVA6 cva6-rv64 cva.json
python -m scripts.h20_inventory RAPPORTS CV32 cv32e40p cv.json
python -m pytest -q tests/test_h20_inventory.py
```

Le JSON conserve chaque site, son inventaire et son premier refus ou sa
règle. Empreintes des lignes triées par parcours natif, dans l'ordre du
tableau initial.

- `01ccb9fc6c480f34c4154e75013fdcaa9a0b0de9e0e24b05f3dda1de90debfde`
- `a3d1d8b0dcccfffaf521c85f910a732af944b7463dbd5fe6dad51234579d281c`

## Contrat d'extension

Base #558 d5a462c. [Tables manuelles](../scripts/h20_oracles.py) par
valeur de sélection pour quatorze multiplexeurs candidats du CV32E40P,
dont des listes d'étiquettes, des défauts, des tranches et des rotations.
Exiger un sélecteur non signé, des étiquettes constantes distinctes et
une couverture binaire totale. Conserver les labels et leur ordinal.
Les valeurs non spécifiées sans défaut, les motifs joker et les conversions
non vérifiées doivent rester refusés. Réconcilier aussi les processus
non sélectionnés et conserver les résultats H19.

Transfert sur un circuit indépendant de deux boucles de sens opposés
avec lecture d'un temporaire écrit dans le bloc. Vérifier la priorité
de (1,0) devant (1,1), (1,2), (0,0), (0,1), (0,2), puis le repli.
L'inversion finale doit utiliser le dernier temporaire. Inclure les échecs
d'initialisation et des mutants de sélection. Les tests de transfert
ne changent aucun dénominateur CPU.

## Résultats de l'extension

[Compilateur](../rtlprep/extended_priority.py), [différence d'ensembles](../scripts/h20_extended.py)
et [rejeu](../scripts/h20_check.py). H19 est conservé. Chaque résultat
antérieurement compilé et chaque processus hors cible sont inchangés.

| always_comb | H19 | H20 | Nouveaux | Encore refusés |
| --- | ---: | ---: | ---: | ---: |
| CVA6, trois instances | 2/14 | 2/14 | 0 | 12 |
| CV32E40P, cœur | 3/66 | 18/66 | 15 | 48 |
| Ensemble de développement | 5/80 | 20/80 | 15 | 60 |

Ces 25 % concernent la compilation sur un périmètre choisi. Ils ne
mesurent ni la quantité d'information conservée ni la fiabilité du CPU.
Le nouveau cas admis est un multiplexeur plat à sortie entière, avec
sélecteur simple de 1 à 8 bits, tranches fixes ou concaténations bornées.
Les codes sont disjoints et couvrent le domaine binaire. Un défaut
explicite couvre les codes restants. En son absence, le dernier item sert
de repli algébrique seulement après contrôle de totalité. Les événements
de la règle représentent les alternatives du multiplexeur. Le champ
`partition` conserve les codes de chaque bras et son ordinal.

Les quatorze tables de 51df950 ont été fixées avant le moteur. Un
quinzième cas est apparu à ID L524–531. La table de ce cas est
**rétrospective**, reconstruite à partir du paquet L63–66 et des champs
d'instruction L258–268. S4, RD, S1 puis zéro, en ordre de sélection.
Les quinze montages confrontent le texte officiel, la table manuelle
et l'équation extraite, avec toutes les valeurs binaires locales en SAT.
Les 108 vecteurs Icarus parcourent chaque code avec données à zéro puis
à un. Ces deux motifs ne distinguent pas toutes les sources. La preuve
symbolique autorise des valeurs différentes. Inverser le bit faible de
la sélection dans chaque équation produit quinze contre-exemples.

Le circuit de transfert vérifie deux boucles unitaires imbriquées
et une lecture après écriture d'une cible entière non signée d'un bit.
La substitution conserve l'état du temporaire au point de lecture.
Sans initialisation, avec une tranche partielle ou au-delà de deux
niveaux, la règle reste refusée. Les 8 192 entrées binaires du circuit
ont été simulées avec Verilator et confrontées en SAT. Le mutant lit
le défaut antérieur aux mises à jour. Le premier essai modifiait aussi
la polarité. Le mutant final conserve l'inversion et isole la lecture
périmée. Les 16 contre-exemples VCD ont été rejoués sur original et mutant.
Ce transfert ne constitue aucune nouvelle admission dans un cœur.

```sh
python -m scripts.h20_extended RAPPORTS CVA6 cva6-rv64 cva-apres.json
python -m scripts.h20_extended RAPPORTS CV32 cv32e40p cv-apres.json
timeout 240 python -m scripts.h20_check RAPPORTS CV32 SORTIE
python -m pytest -q tests/test_h20_extended.py tests/test_h20_inventory.py
```

SORTIE doit être neuf. Yosys 0.71+50 avec slang, Icarus 14.0 et
Verilator 5.040. SHA-256 local du reçu evidence.json incluant les
empreintes des entrées SAT rejouées, susceptibles de varier selon le
solveur, `189903482040f90dac5abb85611172e7c9f99c5292d67cae1c345344a86c37c7`.
Les conflits entre processus, les X/Z, la qualification des deux anciens
candidats et les coûts de recherche restent ouverts.

## Contrat de transfert et de comparaison avant mesure

Base #559 6a87073. Deux expériences distinctes.

1. [Transfert CVA6](../scripts/h20_transfer.py). Soustraire les trois
   instances de développement, sans sélectionner sur le résultat de H.
   Les 401 autres donnent 1 113 processus dont 348 always_comb. Empreinte
   `1f53696935df95886becefd65e7591f3d8f0381f95d37c49c7abd500a5007965`.
   Mesurer le compilateur figé, sans nouvelle admission qualifiée. Une
   séparation par instance ne garantit aucune indépendance par source.
2. [Quatre paires publiques](../scripts/h20_trials.py) indépendantes des
   exemples de développement. [Oracle séparé](../scripts/h20_keys.py)
   pour chaque entrée binaire, avec ligne de la dernière écriture de y.
   Changer une polarité ou la priorité. Conserver même les refus, y
   compris casez. Comparer A fichier brut complet, B déclarations et
   processus entier, R équation et provenance ou repli B explicite.
   Même question sur quatre entrées par circuit, justification et
   citations. Mesurer les entrées complètes en cl100k_base, séparément
   des sorties inconnues. Rejouer les 256 entrées de chaque original
   et de chaque équation livrée. Ne compter aucun repli comme règle.
   Aucun appel API, aucune consultation du jeu réservé. Ce pilote public
   ne remplace pas un futur test en aveugle sur processeur.
