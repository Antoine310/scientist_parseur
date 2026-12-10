# Reprise du moteur RTL après la #291

La base est la [#291 certifiée](https://github.com/Antoine310/scientist_parseur/pull/291#issuecomment-7571048889)
sur `2b5296e6e0b5a7c96b5ae43261fc1509b5f8d87f`.
La [finalité v1.1](roadmap-pilotage-2026-12-08.md#01-finalité-scientifique--clarification-du-9-décembre-2026)
guide les trois lots. Le moteur produit des représentations
d'expressions réutilisables. Les preuves et observations
qualifient leurs contrats. L'essai apparié mesure ensuite
leur éventuelle utilité pour un agent.

| Lot | Axes | Travail |
| --- | --- | --- |
| 1 | A1/B1/C1 | Reconstituer les résidus exacts, composer des conversions binaires et des positions sous contraintes de type. |
| 2 | D1/F1/G2–G3 | Qualifier un périmètre d'écritures de `DECODE`, puis transférer un contrat du moteur sur du RTL CPU distinct. |
| 3 | I1/I2/K1 | Geler un protocole, un barème et des paquets comparables, puis exécuter un essai apparié. |

## Corpus réservé avant adaptation

Pour l'évaluation indépendante du projet, réserver deux unités
OpenTitan et leurs dépendances au commit
`fc1fb41c808f8d22a992c6e6240264126e4af788`. La sélection
s'appuie sur le registre des contrats antérieurs et les noms
dans l'arbre Git. Le contenu de ces unités est réservé jusqu'au
gel du moteur et du protocole.

| Chemin | Blob Git |
| --- | --- |
| `hw/ip/prim/rtl/prim_packer.sv` | `96f4b77626ee284491bc9e7e544fa3ae6d52e335` |
| `hw/ip/prim/rtl/prim_count.sv` | `5b941dbd11e9486f961a070eb99277ac203cf3b9` |

La calibration et l'ajustement des règles restent sur les corpus
de développement. La séparation porte sur les manipulations
faites dans RTLPrep. Ces sources publiques peuvent avoir été
rencontrées pendant l'entraînement des modèles.

## Premier contrat du moteur

Le catalogue #180 contient 160 sites ouverts du cœur et 15
de l'ALU. Les empreintes des trois entrées sont comparées
aux rapports qui servent à lire les chemins exacts. La première
population comprend onze RHS littéraux à deux conversions
dans le cœur et aucun dans l'ALU. Quatre feuilles nommées à
deux conversions forment une population distincte.

Composer les étapes depuis la feuille vers la cible. Un passage
entre deux et quatre états exige largeur et signe identiques.
Le domaine expérimental reste binaire. Les étapes suivantes
distinguent identité de largeur, troncature des bits hauts,
extension à zéro et extension du signe. Un élargissement
avec changement simultané de signe reste refusé, car l'AST
Slang 12.1 omet le type interne de conversion. Les annotations
de repliement servent à corroborer une valeur reconstruite.
Le résultat décrit la valeur du RHS au site et les positions de
la cible. Les gardes, la portée des NBA et les états X/Z
restent en dehors de ce contrat local.

Les onze sites du cœur sont admis, dont sept valeurs locales
de `illegal_insn_o` à 1 et quatre valeurs locales à 0.
Treize positions de cible sont reconstruites. Le nouveau
résidu local est de 149 sites sur le cœur et de 15 sur
l'ALU. Empreinte cœur
`33292e04cd39aa3eb7cfeef80ac569cad6223c3c602fa79009376457ba224996`.
Le rapport #180 et ses dénominateurs restent la référence
historique. Le nouveau partitionnement est accessible par
`python -m scripts.run_integral_conversion_chains --help`.

La fixture Slang 12.1 porte quatre admissions et un refus
de conversion combinée d'état et de largeur. Verilator 5.040
contrôle cinq valeurs de port, dont celle du site refusé.
Le contrôle dynamique établit cette observation dirigée
sur la fixture. La preuve de la présence des onze sites
vient des entrées AST, index et graphe exactes du catalogue #180.

## Positions sous conversions, concaténations et sélections

Le deuxième contrat du moteur suit une occurrence de bit
résolue par identité à travers les sélections fixes et les
concaténations, puis les conversions intégrales bornées.
Un appel de signe doit être explicitement identifié parmi
les deux intrinsèques et conserver la largeur et le domaine.
La sélection dynamique conserve son refus. Les étapes
portent leurs pointeurs AST et le résultat garde les indices
déclarés, même avec une borne non nulle ou une plage ascendante.
Un zéro de remplissage reste une constante locale.
Le contrat concerne le RHS lors de l'évaluation.

Dans chacun des deux tops archivés, la cible résiduelle
`clpx_shift_ex` au site ALU 261 doit recevoir les deux bits
déclarés de `clpx_shift_i`, puis quatorze zéros. Les
pointeurs AST de ces deux décomptes restent distincts.
Dans la fixture exhaustivement simulée, la concaténation
jointe est étendue avec et sans signe et tronquée à deux
bits. Les trois sorties attendues sont calculées depuis les
stimuli, indépendamment de la carte produite.

Cloud Slang et Verilator comparent trois sorties sur
les 256 entrées de la fixture, soit 768 valeurs. Le
premier rejeu statique refusait la plage ascendante.
L'étape de sélection reprend les coordonnées déclarées
avant de normaliser sa largeur relative. Le sélecteur
dynamique reste explicitement refusé. Deux tests unitaires
complètent les cinq de la #292. Les deux sites de l'ALU dans
les deux populations donnent deux sources et quatorze zéros
chacun. Les résidus finaux sont de 148 et 14 sites.
Aucune union inter-top n'est déduite.

## Événements locaux et origine d'écriture dans DECODE

Les scénarios `ecall`, `ecall_step`, `fence` et
`fence_step` reprennent les prémisses #196 et le registre
#197. Chaque scénario rejoint DECODE sans forcer le
contrôleur. Le banc observe successivement front montant,
front descendant, reset asynchrone et relâchement du reset.
La classification demande les niveaux d'horloge et de reset
des deux côtés de l'événement. Un changement simultané reste
hors contrat. Une valeur de registre incompatible est un
écart, distinct d'un refus de liaison de prémisses.

L'origine d'écriture vient de la séquence des sites du modèle
#196, uniquement sur l'échantillonnage. Le port et le registre
du RTL donnent la valeur, sans information directe sur le
site d'origine. Les deux `ecall` sont un contrôle de cette
distinction. Ils ont la même valeur attendue mais leurs
derniers sites modélisés sont 583 et 681. Les valeurs sont
binaires et les événements observés sont séparés. Les 78
statuts ouverts du catalogue #190 restent référencés.

Verilator 5.040 observe seize événements du contrôleur
officiel, dont quatre échantillonnages, huit maintiens
et quatre resets asynchrones. Les quatre jointures de
modèle ont chacune 26 lectures exactes. Les écritures 583
et 681 mènent chacune à la valeur 8. La combinaison `fence`
et pas à pas mène à 13 selon le site 701. Une suite de
contrôles refuse un événement simultané et distingue
un écart de Q d'une prémisse de garde différente. Les
preuves #197 et #202 restent des références distinctes.

## Transfert du moteur au décodeur CVA6

Le décodeur CVA6 `cv32a6_imac_sv32` fait partie du
développement. Les 51 concaténations de sortie collectées
sur la révision `742dc82a0c706e0a3bfb98b709fd3ee06d50d12a`
sont la population du transfert. Le premier rejeu #293
refuse les 51. Les opcodes de package, les littéraux
binaires et les répétitions fixes font partie du contrat
étendu. Une constante nommée exige la résolution exacte
de sa déclaration et la vérification de son initialiseur.
La carte de bits indique la provenance des constantes
et conserve les zéros qui viennent d'une extension.

Un oracle indépendant lit les concaténations dans le
RTL épinglé et les littéraux du package. Il reconstruit les
positions et vérifie aussi la population par ligne. Le banc
C.ADDI4SPN compare la sortie à l'encodage ISA d'un ADDI,
avec immédiat non nul. Il fournit un essai dynamique
ciblé du vrai décodeur, complémentaire aux cartes RHS.

Le moteur et l'oracle des sources s'accordent sur 50 des
51 RHS élaborés, soit 541 positions de signal et 1 059
positions de constantes. Le site 708 reste refusé à cause
de l'inversion imbriquée. La concaténation textuelle
singleton de la ligne 851 est simplifiée en conversion
par Slang et reste hors de la population de forme.
Le premier test de l'oracle a révélé que le package
déclare les opcodes sans type écrit. L'oracle lit maintenant
leurs littéraux binaires, et le moteur vérifie leur type
et leur déclaration élaborée exacte.

Sur le vrai décodeur, Verilator observe les 2 048 entrées
de la famille C.ADDI4SPN. Les 2 040 immédiats non nuls
donnent le mot ADDI attendu. Les huit immédiats nuls
sont signalés illégaux. Les autres familles de décompression
et la faisabilité de leurs gardes restent hors essai.

## Protocole de l'essai sur les deux IP réservées

Le moteur est gelé sur le head du transfert CVA6 avant
l'accès aux sources réservées. Les questions portent
sur des faits vérifiables des deux IP, notamment l'état,
le choix de données et les événements de mise à jour.
Les questions de portée limitée incluent des réponses
indéterminables dans l'unité fournie. Barème et questions
sont gelés avant la première réponse du modèle.

Comparer trois vues pour chaque question et le même
profil RTL. La première donne le texte numéroté de l'IP.
La deuxième donne l'index des symboles et des affectations
ainsi que leurs positions. La troisième ajoute les arbres
extraits et des résultats sémantiques du moteur lorsqu'ils
sont disponibles. Les noms et localisations utilisent des
formats identiques. Les hypothèses propres à chaque vue
restent visibles. Les réponses et l'oracle sont gardés
hors des paquets. Les omissions de contenu sont mesurées
par vue.

Le pilote réutilise Qwen 2.5 Coder 3B Instruct GGUF, le
runtime et le seuil de calibration de la #285. Les mêmes
consignes, plafonds, format de sortie, graine et absence
de cache s'appliquent aux trois modalités. L'ordre est
apparié et mélangé avec une graine publiée. Mesurer les
tokens réellement consommés, le temps, l'exactitude,
l'abstention et les citations valides et suffisantes.
Publier les sorties y compris les refus et échecs.
L'égalité porte sur les plafonds. Le nombre de tokens
utilisés peut varier entre vues. L'essai porte sur deux IP
publiques réservées au projet et un modèle. L'ablation de
l'accès interactif à MCP reste un jalon distinct.

Les 24 paquets couvrent huit questions, trois par modalité
qui sont résolubles sur chacune des deux unités et deux
questions sans réponse liée au timing physique. Les
extraits bruts gardent les lignes 1–299 de `prim_packer`
et 1–162 de `prim_count`. L'oracle fixe les valeurs et
les groupes de citations séparément.

Slang 12.1 élabore les deux configurations par défaut
avec `SYNTHESIS` et les sources épinglées. La vue
`prim_packer` est disponible. La construction de l'index
de `prim_count` refuse `unproven_generate_instance_scope`.
Ses quatre questions restent dans les trois modalités.
Les huit paquets index/sémantique du compteur exposent
le refus avec zéro ancre visible. Le moteur figé reste
celui de la #295. Ce défaut constitue une dette de
généralisation. Les scores devront séparer l'échec de
disponibilité du raisonnement sur les vues disponibles.

## Résultat apparié du pilote réservé

Les 24 réponses du Qwen Coder 3B sont terminées sous
le même plafond de 6 000 tokens d'entrée et 128 en
sortie. La lecture a vérifié zéro token de cache par essai.
Le rejeu du barème sur les sorties brutes restitue les
scores à l'identique.

| Vue | Exactitude / 8 | Exactes avec citations complètes | Tokens d'entrée | Temps cumulé |
| --- | ---: | ---: | ---: | ---: |
| RTL brut | 4 | 0 | 25 581 | 686,189 s |
| Index | 2 | 1 | 1 526 | 48,235 s |
| Sémantique | 2 | 1 | 3 195 | 94,283 s |

Sur les quatre questions de `prim_packer`, où les
trois vues sont disponibles, le RTL brut donne 2 bonnes
réponses, l'index et la vue sémantique une chacun.
Leurs coûts d'entrée sont de 15 280, 981 et 2 650 tokens.
Les deux vues produites par le moteur donnent la même
réponse et une citation suffisante pour le bit de
`data_o`. Les trois vues se trompent sur l'effet de
`flush_done` avant le front d'horloge.

Sur `prim_count`, chacune des vues refusées conduit à
quatre abstentions. Le RTL brut répond correctement à
deux questions et affirme une fréquence sans source.
Au total le modèle fait quatre affirmations sur les six
essais relatifs au timing physique absent, deux depuis
le RTL brut et une dans chaque autre condition. Aucune
citation ne référence une ancre absente de son paquet.
La baisse du coût total inclut les huit entrées de refus.
Ces résultats portent sur huit questions, deux IP publiques
et un seul modèle. Le gain sémantique sur le raisonnement
et l'apport d'un MCP interactif restent à mesurer.

Les [sorties et scores versionnés](../benchmarks/runs/heldout-rtl-pr297/)
permettent de rejouer le barème sur les paquets archivés.
Cette campagne fournit deux suites pour le moteur
d'identité et la temporalité. La première cible le scope
`generate` refusé en partant de fixtures puis d'un autre
corpus de développement. La seconde porte sur la
représentation des phases entre les gardes combinatoires
et les mises à jour de registre. Les IP de ce pilote
restent une référence gelée pour comparer les effets.
