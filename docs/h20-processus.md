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

### Mesures et anomalie des indices

Sur les 348 occurrences de transfert, trois compilations, 345 refus et
765 autres processus hors cible. Premiers obstacles les plus fréquents
sur les 345 refus, expression conditionnelle (71), domaine d'indice (66),
processus incomplet (58) et cible (44). Conserver le JSON complet,
empreinte des lignes du compilateur #559
`047c1a7debb91e4eeffd0675fa520c93a8d83214d7c7b2c1562347dc5b828282`.
Les occurrences répétées ne sont pas des exemples indépendants.

Les huit circuits du gel 5687a2e sont initialement refusés, six sur des
indices littéraux non dimensionnés et deux sur casez. Le diagnostic
« domaine dynamique » était donc trop large. [FixedRead](../rtlprep/extended_priority.py)
expérimental autorise en lecture un bit constant connu dans les bornes
d'un vecteur nommé non signé [N-1:0], N de 1 à 256. Conserver #559
inchangé pour toutes les mesures CPU. Les indices hors plage et X des
tests négatifs sont déjà refusés par slang en élaboration stricte.

[Préparation et contrôle des messages](../scripts/h20_comparison.py).
Six équations, deux replis. Simulation Icarus des 2 048 entrées binaires
du RTL et comparaison exhaustive des 1 536 valeurs et lignes d'écriture
des équations effectivement livrées. Les 512 entrées casez n'ont
qu'un contrôle de valeur du RTL. Les lignes attendues du repli
restent manuelles. Les quatre questions appariées distinguent leurs
variantes. Pour mux0 les quatre résultats sont identiques, ce qui
limite une notation fondée sur le bit seul.

| Deux variantes, question incluse | A | B | R |
| --- | ---: | ---: | ---: |
| Sélection | 407 | 349 | 414 |
| Ordre | 370 | 312 | 346 |
| Temporaire | 355 | 297 | 297 |
| Joker avec repli | 371 | 313 | 333 |
| Total cl100k_base | 1 503 | 1 271 | 1 390 |

R coûte 7,52 % de moins que A et 9,36 % de plus que B. R ne bat B
sur aucun de ces petits circuits. Compter la justification et les
citations séparément lors d'une future expérience. Aucune conclusion
sur les performances des modèles ou la consommation facturée.

### Complément rétrospectif sur sources réelles

Préparer le même contraste pour **tous** les trois candidats de
transfert. Ne pas l'amalgamer au panel synthétique. Le premier
relie les sept champs homonymes de cvxif_resp_i aux sorties locales
x_* (L833–839), sous l'hypothèse que la branche est élaborée.
Le second donne flu_ready_o seulement pour 11 (L420). Pour le
multiplicateur, attendre 11 sur MULH (L101 et 102), 10 sur MULHSU
(L105 et **97**) et 00 sinon (L108 et 109). Vérifier des projections
binaires locales avec des codes distincts abstraits pour ces deux
opérations et des champs de réponse libres. N'en déduire aucune
validation du paquet, des encodages ou de l'activation d'une interface.

### Trois contrastes réels sur CVA6

[Rejeu rétrospectif](../scripts/h20_real.py), issu des constats du
commit f6376bd. Trois projections SAT sur extraits originaux et équations
affichées, avec les lignes de dernière écriture et les références
manuelles. Réfutation et rejeu Icarus de trois mutants, perte du champ
result, OU au lieu de ET et mauvaise ligne de sign_b sur MULHSU sans
modifier sa valeur. Le premier montage de test CV-X-IF lisait le bus à
l'initialisation, rejeté par slang. La liaison du banc est désormais
continue. Aucun changement de source. Les largeurs de champs reprennent
la vue élaborée. L'indépendance concerne les relations et les lignes,
pas la définition du type. La preuve du multiplicateur distingue deux
codes symbolisés par 1 et 2 et les autres codes par 0 ou 3.

| Processus | A fichier numéroté | B bloc numéroté | R équations et lignes |
| --- | ---: | ---: | ---: |
| CV-X-IF | 28 127 | 192 | 203 |
| FLU | 10 097 | 83 | 78 |
| Multiplicateur | 2 131 | 224 | 290 |
| Total cl100k_base | 40 355 | 499 | 571 |

La réduction face au fichier entier confond sélection et représentation.
Avec la même sélection locale, R économise cinq tokens sur FLU et
coûte 72 tokens supplémentaires au total (+14,43 %). Ces trois questions
sont choisies **après** compilation, distinctes du pilote à huit circuits.
Ni score LLM ni estimation du coût total. La réserve reste intacte.
O8-H reste prioritaire pour les expressions conditionnelles et la
distinction entre indices constants et variables. Évaluer la factorisation
des gardes et des citations à information constante avant O8-J et O9.

### Reproduction

Utiliser des destinations neuves, les rapports et la révision CVA6
de H19, tiktoken 0.12.0 et l'archive js-tiktoken 1.0.21 vérifiée par
[le chargeur hors ligne](../rtlprep/offline_tokens.py).

```sh
python -m scripts.h20_transfer RAPPORTS CVA6 transfert.json
python -m scripts.h20_comparison ARCHIVE pilote
python -m scripts.h20_real RAPPORTS CVA6 ARCHIVE diagnostic
python -m pytest -q tests/test_h20_comparison.py
```

Chaque dossier messages contient seulement les requêtes. Les reçus
et le corrigé du pilote restent à l'extérieur. SHA-256 des receipt.json
pilote puis diagnostic.

- `547244f29a72d50622739ac79d6e04c548e443a426b5b362c86477e20ef0082f`
- `bd089298cabd30293ab9eeea5cced3123f94baa3831a967f8f4bf579dedcc7cd`

78 tests ciblés. Suite locale complète, 5 078 réussis et 10 ignorés.
Deux premiers tests négatifs attendaient un refus du compilateur là
où slang rejetait déjà la source. Ils exigent désormais cette erreur
d'élaboration précise. Les dix tests ignorés restent hors du bilan de succès.
Les certificats pré-fusion, lorsqu'ils existent, figurent sur les
PR [558](https://github.com/Antoine310/scientist_parseur/pull/558),
[559](https://github.com/Antoine310/scientist_parseur/pull/559) et
[560](https://github.com/Antoine310/scientist_parseur/pull/560).
