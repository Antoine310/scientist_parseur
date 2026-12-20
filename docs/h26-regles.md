# H26 · Des refus aux règles locales

Base [#573 certifiée](https://github.com/Antoine310/scientist_parseur/pull/573#issuecomment-7877567349)
à `720f0fe989aca4ebdd1590a8ab658e93def69274`. Après la vérification des
[contextes livrés](h25-livraison.md), revenir au compilateur de
[H20](h20-processus.md). Une syntaxe consultable reste distincte d’une
règle qualifiée. Préserver les 405 refus historiques H21, les sites H22
à H25, les mesures négatives et les dettes antérieures.

## Contrat préalable

- **A.** Retrouver les 71 et 66 premiers refus dans le transfert CVA6
  RV64, sur 401 instances, 1 113 processus dont 348 always_comb. Contrôler
  l’ensemble des clés et les sorties de #559. Établir le site exact de
  la première conditionnelle ou sélection en cause. Distinguer constante,
  paramètre d’élaboration, itérateur et adresse variable. Confronter
  l’instrumentation du compilateur à un témoin indépendant par ligne et
  expression. Compter aussi les sources distinctes et les répétitions.
- **B.** Étendre la grammaire sur les formes constatées. Contrôler les
  branches, les domaines finis, les limites de largeur et les priorités.
  Pour toute nouvelle compilation sur les périmètres examinés, séparer
  candidature et qualification. Réconcilier aussi les cas dont seul le
  premier obstacle a changé.
- **C.** Étudier la composition temporelle sur les lectures de tableau,
  en distinguant valeur combinatoire, écriture au front, état antérieur
  et priorité. Figer les hypothèses, les témoins et les refus avant
  admission. Ne jamais transformer un accès potentiel en accès exécuté.

Reprendre aussi les 14 processus combinatoires de développement CVA6 et
les 66 du CV32E40P. Le transfert observé devient un corpus de développement
pour ces extensions. Ne pas revendiquer une généralisation aveugle.
Les occurrences d’un même bloc instancié plusieurs fois ne sont pas
indépendantes. Rejeter toute modification du bilan historique, tout
changement de configuration ou disparition de clé. Conserver séparément
les 96 et 765 processus hors du compilateur combinatoire.

Les validations sur données binaires isolées n’établissent ni la
sémantique complète X/Z, ni l’atteignabilité, ni la correction globale
du processeur. Prévoir des mutants et des contrôles négatifs. Aucun
changement du RTL, des 50 jobs, du MCP historique ou des dénominateurs.
Aucune inférence LLM. Conserver H27, H28 et O9 pour la suite.

## A · Témoin préalable des obstacles

Contrat cbde0e2. À partir des clés H21 et des fichiers RTL épinglés,
[scripts.h26_reference](../scripts/h26_reference.py) fixe 20 sites de
processus et la position exacte du point d’interrogation ou du sélecteur
attendu. Choix manuel effectué après connaissance du classement H20 et
avant instrumentation. La source est commune. Les colonnes sont calculées
sur les octets et les attentes distinguent le fichier, l’instance et le slot.

| Premier refus | Attente | Visites |
|---|---|---:|
| Conditionnelle | Paramètre de configuration | 63 |
| Conditionnelle | Signal | 8 |
| Domaine d’indice | Littéral | 42 |
| Domaine d’indice | Paramètre issu de generate | 24 |

Empreinte des 137 attentes
`40ca4c4f93db29f2da00610906e7a4b89cedc4f866f6ac21dfdc4216c1ac8d57`.
Si elles sont confirmées, aucun de ces 66 premiers échecs n’exige un
indice d’exécution libre. Cela ne préjuge pas des indices suivants.

### A · Résultats

L’instrumentation de l’ancien compilateur atteint les 137 positions et
catégories du témoin 5abbff1, sur 20 débuts physiques distincts. Les 66
indices sont dans leur domaine et connus à l’élaboration. Parmi eux,
36 correspondent au zéro de `rdata_q[i][0]` dans 36 instances de mémoire
avec dimension [0:0]. Le motif « dynamic index domain » ne suffit donc
pas à décrire la difficulté. Les 63 gardes paramétriques proviennent
d’un seul bloc, avec 56 valeurs nulles et sept valeurs à un.

Les trois empreintes de résultats du compilateur historique, recalculées
sur les mêmes partitions, concordent avec H21. Aucun gain de compilation
n’est attribué à cette instrumentation. Les 66 et 14 processus de
développement restent à 18 et 2 compilations. Les 348 du transfert
restent à trois. Les 861 autres processus restent hors cible. Les
valeurs de paramètres et largeurs sont celles du frontal partagé.
Le témoin manuel contrôle les positions et catégories, sans valider
lui-même toutes ces valeurs.

Utiliser les sources, outils et archives de [H20](h20-processus.md)
et le reçu H21 `562.json` de la même configuration dans VUES. DESIGN
vaut `cv32e40p` ou `cva6-rv64`. Écrire dans un fichier neuf.

```sh
python -m scripts.h26_reference RAPPORTS RACINE DESIGN VUES
python -m scripts.h26_obstacles RAPPORTS RACINE DESIGN VUES SORTIE
python -m pytest -q tests/test_h19*.py tests/test_h20*.py tests/test_h21*.py tests/test_h26*.py
```

89 tests ciblés réussis. Empreintes des rapports A dans l’ordre CV32E40P,
CVA6 RV64.

- `430fb28a55f5108aa0662575cd19144d000fe9749bfc2d0bd64b900ecaede88d`
- `473ffea517813756eea93d503bb87bdc277a8bb498fed43e1b46ce7abe379714`

## B · Contrat des conditionnelles et des priorités

Sur 0e52733, choisir uniquement les processus du transfert dont le premier
refus était `unsupported expression ConditionalOp`. Appliquer une
extension générique à ces 71 clés. Toute autre ligne, tout ancien succès
et tout hors-périmètre doivent conserver leur contenu. Distinguer une
branche calculée à partir d’un paramètre d’une garde sur donnée libre.
Conserver les écritures des branches inactives avec leur justification.
Refuser une adresse hors bornes dans une branche active, une expression
signée non traitée ou un repli non établi.

Les témoins manuels attendus sur les sources des 20 sites de A concernent
quatre comportements des huit sites de conditionnelle.

- LZC L65. Identité ou inversion de l’ordre des bits selon MODE.
- EX L313, 426, 460, 530 et 652. Sélection sur validité, sinon zéro.
  Dans la configuration à une voie, conserver les copies des opérandes
  et de tinst ainsi que le défaut de spéculation.
- Classification flottante L299. Priorité normal, sous-normal, zéro,
  infini puis NaN, avec repli QNAN. Signes et indicateur de NaN
  signalant libres, y compris les combinaisons de classes incohérentes.
- File d’instructions L450. La reprise à l’adresse d’entrée domine
  le changement de PC sur consommation. Elle efface aussi la demande
  de remise à zéro, même en présence simultanée d’un flush.

Comparer les équations et les lignes de dernière écriture à des tables
indépendantes. Comparer les valeurs aux extraits physiques. Dédupliquer
les preuves seulement à contexte, texte et équations identiques.
Conserver les mutants, les cas inadmissibles et les premières difficultés
qui apparaissent après l’extension. Toute valeur de champ ou de paramètre
issue du frontal est une hypothèse de la preuve locale.

### Témoin B avant extension

Après c2c1550, les [interfaces et tables](../scripts/h26_choice_reference.py)
fixent 71 clés et 16 projections locales distinctes. Neuf couples
(largeur, MODE) pour le réordonnancement, cinq blocs EX, un classement
et une file d’instructions. Les indicateurs de classification sont
libres, avec une abstraction des seuls champs consultés. Les adresses,
données, validations et signes du montage sont binaires. Les constantes
de configuration de la garde de voie supplémentaire sont contrôlées
sur le frontal, qui confirme aussi les dix codes de classe.
Référence complète par clé, extraits et témoins compris
`bd40b345c508991b7065ae1d55e39fc2bd2f2436143703407df446ea4639d3c6`.

### Mise en œuvre et contrôles négatifs de B

Le nouveau compilateur [Guarded](../rtlprep/guarded_priority.py)
réutilise le parcours H20. Il garde les branches de l’opérateur ternaire
et leurs largeurs, énumère les indices affines non débordants et conserve
la trace des spécialisations de garde. Les feuilles d’une chaîne
if/else complète doivent affecter la même cible entière. Son premier
événement peut servir de repli algébrique parce que les chemins
sont disjoints et couvrent le domaine binaire. Les tests de ce premier
chemin restent enregistrés. La visite du corps ne confond pas les
écritures d’une branche rendue inactive par paramètre avec des mises à jour.

Première exploration sur les 66 indices, en dehors du score de B.
Après résolution de l’adresse, d’autres limites apparaissent, notamment
une borne de boucle pour les 36 SRAM et un temporaire pour les douze
classifieurs. L’extension de B ne suffit à compiler aucun de ces 66 blocs.

Le premier essai local a rencontré un attribut de type absent de
pyslang. Le contrôle utilise désormais le type canonique. Le premier
test de rétroaction rendait un diagnostic de défaut manquant. Le moteur
diagnostique maintenant la lecture d’une destination sans événement
antérieur avant toute substitution. L’archive OSS CAD Suite épinglée
a fourni le répertoire share/yosys manquant dans le cache partiel.

Le banc de preuve initial liait à zéro un fil de configuration. Le
frontal signalait des sélections hors bornes dans la voie inactive.
Rétablir un paramètre statique à zéro permet de conserver l’extrait
original et la configuration à une voie. Icarus échoue sur le membre
de ce paramètre structuré et, avec un fil, sur pc_j[2]. Utiliser
Verilator avec la même valeur statique que la preuve. La compilation
locale utilise le lieur système, sans ccache ni mold. Un avertissement
de largeur du générateur de vecteurs a été corrigé par un prédicat
explicite. Les diagnostics SELRANGE des cinq montages EX sont contrôlés
comme résultats attendus, exactement deux par bloc sur les deux lignes
enregistrées de la voie inactive. Tout autre avertissement Verilator
ou absence de diagnostic enregistré invalide le contrôle. Aucun
avertissement n’est filtré dans les workflows historiques.

### Résultats B

Le code 2ff8ffd compile les **71/71** clés de la sélection, avec
99 écritures syntaxiques dont dix gardées inactives par la configuration.
Les portées de développement restent identiques. Le transfert passe de
3 à 74 compilations sur 348 dans ce parcours optatif, avec 274 refus.
Pour chaque clé, l’ensemble des sorties, les largeurs, les ancres de
cible et les branches inactives concordent avec le témoin. La preuve
est mutualisée uniquement à spécification, texte et équations rendues
identiques. Elle porte sur seize projections pour ces 71 occurrences.

- Yosys 0.71+50 et slang, 16 preuves SAT binaires réussies confrontant
  valeurs du RTL, équations et oracles. Les lignes de dernière écriture
  calculées par la règle sont comparées aux lignes de l’oracle manuel.
  Elles ne proviennent pas d’une observation dynamique des writers.
- 16 mutants réfutés et contre-exemples VCD rejoués. 4 134 vecteurs
  binaires supplémentaires, exhaustifs pour les entrées de huit bits
  ou moins, sinon motifs à un seul bit actif ou inactif, zéro et uns.
  Dix simulations Icarus 14.0 et six Verilator 5.040. Les dix diagnostics
  de la voie inactive ont été retrouvés aux lignes attendues.
- Ces preuves ne portent ni sur le calcul de MODE ou de la configuration
  amont, ni sur les dépendances du reste du CPU. Les entrées de chaque
  projection sont libres et les champs inutilisés peuvent être omis.
  Le protocole n’a pas activé la deuxième voie.

```sh
python -m scripts.h26_choice_reference RAPPORTS CVA6 VUES_CVA6
timeout 540 python -m scripts.h26_choices RAPPORTS RACINE DESIGN VUES SORTIE
```

107 tests ciblés réussis. Empreintes B, y compris les témoins de
réfutation du solveur qui peuvent varier avec la chaîne d’outils.

- `f33cf606c0ae218df61206dcfe7cb066dc813d4ed2e85332b36ec94e4482baad`
- `97f1bbe8e100cb82bffa025e123d3dc5846a72c3c75d2a861434a7e76c2fd4da`

## C · Contrat des 66 indices et du lien temporel

Après 653a22e. Mesurer la prochaine limite sur chacune des 66 clés
sans effacer le constat initial. Reprendre les 71 compilations de B
à l’identique. Un indice reconnu n’autorise pas à admettre le reste
d’un processus. Conserver les temporaires partiels, motifs d’affectation
et autres limites constatés lors de l’exploration.

Les 36 instances SRAM ont la même interface observée par le frontal.
Une voie, une étape, 256 mots de 64 bits, huit octets de huit bits,
adresse sur huit bits, initialisation de simulation désactivée.
Contrôler la totalité de ces hypothèses par instance. Généraliser la
lecture de tableaux et les écritures à indices imbriqués sous contrôle
de domaine. Pour la boucle interne vide, conserver le site syntaxique
avec la justification de l’absence d’itération.

### Attentes temporelles avant implémentation

Lier la sortie combinatoire à l’écriture non bloquante du registre
effectivement élaborée dans la même instance. Vérifier noms liés,
positions, front, polarité et conditions plutôt que la seule similitude
des textes. Sur le sous-ensemble déclaré du véritable tc_sram, attendre
les relations suivantes à partir d’un état binaire libre.

- La sortie courante est la donnée enregistrée. Hors reset, au front
  montant, une lecture échantillonne l’ancien mot à l’adresse demandée
  et mémorise cette adresse. Sinon le mot est pris à la dernière adresse
  lue. Une écriture n’avance pas cette adresse.
- Une écriture ne modifie que les octets activés du mot adressé. En
  collision avec la dernière adresse lue, la donnée échantillonnée
  au même front est celle d’avant l’écriture. Une lecture ultérieure
  peut voir le mot mis à jour.
- Le reset actif bas réinitialise l’adresse mémorisée. Dans la branche
  sans initialisation, il ne force pas à zéro le registre de sortie
  ni le contenu mémoire. Ne pas supposer la valeur initiale connue.

Viser une comparaison formelle binaire de la lecture et des projections
d’état avec les extraits épinglés, plus une simulation sur le module
original incluant collisions, masques, maintien et reset. Tester des
mutations distinguant valeur antérieure, choix d’adresse et délai.
Ne pas extrapoler à d’autres latences, aux accès multiports ou au CPU.

### C · Témoin indépendant de la mémoire

Après le contrat 6e647d3, [l’oracle par octet](../scripts/h26_memory_reference.py)
fixe les positions, paramètres et attentes avant extension du compilateur.
Le registre de données correspond à la **ligne 140** (boucle ligne 139).
Sur le fichier complet épinglé
`32e9cb89cf89902e9fa566a66f931f6fe00a616cd426ba440b1e634d0caeb607`,
Verilator 5.040 refuse d’abord trois avertissements. Le banc conserve les
diagnostics et impose ensuite exactement leur liste, position et texte.
Les lignes 93 et 96 concernent la largeur du mode de simulation et une
troncature dans l’initialisation aléatoire non utilisée. Ligne 118,
la comparaison non signée est constante pour la boucle vide.

Le banc local de 1 031 cycles compare l’adresse retenue, la sortie et
le mot à l’adresse d’entrée avant et après le front. Respectivement
2 060, 2 055 et 1 802 comparaisons réussies, 2, 7 et 260 observations
initiales exclues car inconnues. Les 256 adresses et 256 masques ont
été visités, sans produit cartésien exhaustif. Les 255 collisions avec
masque non nul distinguent lecture ancienne et écriture immédiate.
Le reset observé entre fronts remet l’adresse à zéro sans effacer la
donnée connue. Il s’agit d’une simulation de composant.

### C · Compilateur et lien au front

Après 9ddfdc9, [Indexed](../rtlprep/indexed_priority.py) admet deux axes
empaquetés descendants à origine zéro, sous contrôle de la largeur,
des coordonnées et de la couverture de chaque cellule. Le dernier axe
varie le plus vite. Le parcours des boucles conserve l’origine physique
des affectations. Seules les adresses binaires non signées couvrant
exactement un tableau fixe descendant sont admises pour la nouvelle
lecture mémoire. Le chemin historique reste exécutable séparément.

[Le relevé des registres](../rtlprep/register_links.py) compare les
symboles liés des deux processus, les deux événements, les affectations
non bloquantes, leurs chemins et les domaines nominaux des boucles.
Un lien est un témoin structurel. Dans les 36 instances, la liste des
producteurs et lecteurs syntaxiques conserve la ligne 119. La règle
l’identifie séparément comme inactive pour Latency égal à un, car le
domaine de la boucle est vide. En dehors de cette boucle, la ligne 117
lit le registre courant, la ligne 121 calcule l’entrée du registre et
la ligne 140 échantillonne cette entrée. Le contrôle par instance impose
aussi les dimensions et types effectifs des douze signaux, les dix
paramètres et les quatre sites d’écriture du bloc séquentiel. Aucune
hypothèse d’unicité globale des sources ne découle du seul lien.

Premiers essais. Un contrôle de symbole avec une expression sans base
nommée a échoué dans pyslang. Cette expression ne peut plus fournir le
lien. Le test négatif d’indice constant hors limites est déjà rejeté par
le frontal strict. Il vérifie ce rejet et un test séparé dépasse la borne
via un itérateur. Les tests incluent des matrices à une, deux et quatre
étapes, les noms masqués, les écritures concurrentes dans le même bloc,
les domaines incomplets, les pertes de lignes de simulation et la
dérive de la référence B. 141 tests ciblés réussis.

### C · Validation du code 396df67

[Le montage de preuve](../scripts/h26_memory_proof.py) reprend sans
édition les lignes 115–123 et 130–161 dans une enveloppe spécialisée.
Il compare les deux équations du compilateur et les valeurs de référence.
Une adresse libre désigne le mot dont chaque octet est comparé après
écriture. La donnée échantillonnée doit provenir du contenu antérieur.

Le premier essai SAT après mise à plat de la mémoire a nécessité
1 304 092 variables et 3 492 003 clauses. Après correction d’un
séparateur de commandes Yosys, la projection exploratoire et son mutant
de délai ont donné les résultats attendus. Pour le protocole final,
conserver la mémoire symbolique en SMT. Yosys 0.71+50 avec slang et
Bitwuzla 0.9.1. État de départ binaire libre, une transition synchrone,
reset inactif aux deux instants. Le diagnostic de chargement asynchrone
absent pour rdata_q est obligatoire et conservé. Le reset asynchrone
n’est pas couvert par cette preuve.

| Propriété testée sur les extraits | Résultat pour la négation |
|---|---|
| Sortie courante et choix du mot, RTL et équations | insatisfaisable |
| Donnée au front, adresse retenue, octets du mot arbitraire | insatisfaisable |
| Variante sans délai | satisfaisable |
| Variante lisant toujours l’adresse d’entrée | satisfaisable |
| Variante lisant le mot après écriture | satisfaisable |
| Variante ignorant le masque | satisfaisable |

Un seul montage pour les 36 paires contrôlées à spécialisation,
équations, chemins et liens identiques. Les quatre contre-exemples
existent dans le modèle formel. La simulation du module complet
utilise les stimuli séparés de l’oracle par octet. Ce n’est pas un
rejeu des quatre modèles SMT. Empreinte du montage
`66d7fa17c1985ff81623e72d5b95f2cc36f11dfff5fc2c97220fd933b7798dba`.

### Réconciliation finale

| Périmètre | always_comb | Compilés H20 | Après B | Après C | Refus après C | Autres processus |
|---|---:|---:|---:|---:|---:|---:|
| CV32E40P | 66 | 18 | 18 | 18 | 48 | 61 |
| CVA6 développement | 14 | 2 | 2 | 2 | 12 | 35 |
| CVA6 transfert | 348 | 3 | 74 | 110 | 238 | 765 |
| Total | 428 | 23 | 94 | 130 | 298 | 861 |

Les 107 nouvelles compilations couvrent **9 des 20 positions physiques**
retenues. Les 63 occurrences de lzc et 36 de tc_sram pèsent fortement
dans les résultats par instance. Les 71 résultats de B restent identiques.
Les 66 refus d’indice se répartissent en 36 compilations et 30 nouveaux
premiers obstacles sur onze positions. Il reste 208 autres refus dans
le transfert et 60 en développement. Les 405 refus H21 et les deux
anciennes compilations CV32E40P ALU et IF sans oracle dédié restent
consultables. Ce parcours optatif ne change pas la livraison MCP.

| Prochaine limite pour les indices | Occurrences |
|---|---:|
| Temporaire partiellement écrit ou sélectionné | 12 |
| Motif d’affectation structuré | 5 |
| Sélection de plage | 4 |
| Domaine empaqueté fixe | 2 |
| Conversion | 2 |
| Cible non admise | 2 |
| Exigence d’expression non signée | 2 |
| Littéral | 1 |

La part compilée passe de 0,86 % à 31,61 % sur le transfert et de
5,37 % à 30,37 % sur les trois périmètres. Ces ratios mesurent le
sous-ensemble de processus dont le compilateur produit une règle.
Ils ne mesurent ni le pourcentage du RTL conservé, ni la validité
globale du CPU, ni un gain pour les modèles.

### Reproduire C

Utiliser les entrées de A. Dans chaque dossier VUES, conserver
`562.json` et ajouter la sortie de B nommée `575.json`. Les empreintes
sont vérifiées avant d’exécuter les contrôles du nouveau périmètre.

```sh
timeout 540 python -m scripts.h26_pipeline RAPPORTS RACINE DESIGN VUES SORTIE
python -m pytest -q tests/test_h19* tests/test_h20* tests/test_h21* tests/test_h26*
python -m pytest -q
```

Localement, 141 tests ciblés et 5 297 tests dans la suite complète
avec les deux corpus épinglés accessibles. Sorties de C dans l’ordre
CV32E40P, CVA6 RV64.

- `2ad37b4e580451a280afe50dd9229e28477c66cffa73ddfa82a6de4dd3426dee`
- `1bdc295b38739b3f0a4f31e3af19d801b40bd0a19319618831436c5d9e0295ad`

Consulter les commentaires de [#574](https://github.com/Antoine310/scientist_parseur/pull/574#issuecomment-7877867730),
[#575](https://github.com/Antoine310/scientist_parseur/pull/575) et
[#576](https://github.com/Antoine310/scientist_parseur/pull/576)
pour les CI, relectures des archives et certifications sur les heads
exacts. H27 doit conserver les refus et les provenances lors de la
factorisation. Aucune nouvelle expérience de modèle dans H26.
