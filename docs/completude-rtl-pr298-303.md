# Identités élaborées et mesure de la complétude

La [#297 certifiée](https://github.com/Antoine310/scientist_parseur/pull/297#issuecomment-7583770645)
a constaté un refus sur les instances répétées du compteur
OpenTitan. L'expérience et son moteur restent figés
sur le commit certifié pour le rejeu de ses paquets.

## #298 · Première identité de boucle generate

Le cas de développement distinct contient des indices
4, 1 et −2 et deux branches nommées. L'oracle source
fixe les chemins, leurs rattachements et les types
des ports avant l'implémentation. Une instance dans
une boucle active reçoit son indice du paramètre
implicite local issu de l'élaboration. Le nom seul,
l'ordre de parcours et le numéro de construction
sont insuffisants. Les preuves individuelles viennent
aussi des sélections de scope du frontend Slang et
des observations Verilator des trois ports de sortie.

Le premier contrat couvre une boucle nommée qui
contient une instance active. Les blocs sans instance
conservent leurs représentations historiques.
`InstanceArray` et les scopes sans identité démontrée
gardent des refus distincts. Aucune adresse de l'AST
n'entre dans les noms persistés.

## #299 · Inventaire de référence permanent

Le premier périmètre inventorie instances, branches
generate, déclarations, affectations et connexions
dans une élaboration explicite. Le recensement
génère son propre ensemble d'occurrences à partir
des sorties du frontend, avec pointeurs AST et ancrages
source. Aucun filtre de la représentation RTLPrep
ne fixe le dénominateur. Les écarts de l'oracle ou
les budgets d'extraction rendent le rapport incomplet.

Le rapprochement doit séparer la présence et la
fidélité. Des reçus comparables font ressortir les
faits représentés, partiels, non supportés, hors
périmètre avec motif et omis. Les preuves locales
sont rapportées sur une dimension distincte et par
propriété. Les ensembles d'identités et les comptes
par famille doivent se réconcilier exactement.

## Suites prévues

Les prochains contrats transfèrent la mesure sur
plusieurs architectures, réduisent les refus par
famille, puis confrontent des faits temporels et les
vues destinées aux agents sur des tâches réservées.

### Contrat de la première mesure reproductible

Le recensement parcourt l'AST Slang strict avant tout
appel à l'indexeur ou au graphe. Il compte notamment
instances, scopes generate, déclarations, affectations,
liaisons de ports, expressions et événements. Les
branches inactives sérialisées et les adaptateurs de
sortie de port gardent un motif de hors périmètre.
Les types de nœuds sans famille versionnée sont
inventoriés séparément. La v1 mesure les occurrences
de cette élaboration Slang. Le rapprochement inter-frontends
et l'exhaustivité vis-à-vis du texte source resteront
des validations indépendantes.

La clé stable repose sur la configuration, le pointeur
AST et la famille. Le profil de configuration contient
les fichiers ordonnés, macros, includes utilisés et
la version du frontend. Les exemples sans ancre
source gardent leur pointeur. Le rapprochement avec
les producteurs se fait dans le même AST, par objet
exact, avec un pointeur publié dans la vue. Une absence
sans disposition du producteur est une omission de la
vue suivie. Un échec de la vue, un budget atteint ou une
famille sans adaptateur laisse une occurrence non évaluée.
La qualification reste distincte même pour une
information entièrement représentée.

L'oracle de la fixture #298 attend quatre instances,
six connexions et six affectations matérielles. Les
trois adaptateurs de ports sortants sont hors périmètre
des affectations. Trois itérations et trois corps
actifs sont recoupés avec leurs indices signés et
leurs ports. Un contrôle supprimera un reçu et
préservera le dénominateur.

### Reproduire la mesure

```bash
python -m rtlprep completeness chemin/design.json --root chemin --out reports/mesure
```

Le manifeste fixe le top et l'ordre des sources, puis le
frontend rapporte les fichiers ouverts. Les états de la
vue et leurs pointeurs résident dans `completeness.json`.
Chaque vue disponible a son empreinte et son fichier.
Le même AST peut contenir des dispositions indépendantes
pour la structure et les expressions. Les arêtes de port
sont partielles car elles sont au niveau du signal. Le
rapport expose aussi les familles sans adaptateur précis.
La fidélité sémantique reste `not_assessed` dans cette v1.

Cloud reproduit quatre instances, six affectations
représentées et six connexions partielles. Les trois
affectations internes d'adaptation de port et le pas
d'élaboration de la boucle sont hors périmètre des
affectations matérielles. Les trois contrôles ciblés
incluent la suppression d'un reçu et la perte complète
de l'index, avec le même dénominateur de référence.

## #300 · Transfert et second frontend

Comparer la même mesure sur le décodeur CVA6 historique
`cv32a6_imac_sv32` et sur le compteur OpenTitan par
défaut avec `prim_flop` générique et `SYNTHESIS`.
Les blobs et l'ordre des fichiers sont figés pour
chacun. Verilator 5.040 fournit indépendamment la
hiérarchie XML. Le rapprochement compare les chemins,
modules d'origine et ancrages d'instanciations. Les
encodages XML des indices sont décodés explicitement.
Une position, un module ou un chemin incompatible
doit être refusé. Ce contrôle qualifie la famille
instance. Les autres familles restent visibles dans
la mesure Slang, avec leurs dispositions de présence.

Les oracles attendent deux instances pour le décodeur
et trois pour le compteur, avec deux spécialisations
de `prim_flop`. Le résultat historique #297 reste une
expérience gelée avec l'ancien indexeur. Ce nouveau
rejeu mesure la régression et la transférabilité.

| Périmètre | Instances confirmées | Affectations représentées dans le périmètre | Connexions partielles |
| --- | ---: | ---: | ---: |
| Décodeur CVA6 | 2 | 93/93 | 6/6 |
| Compteur OpenTitan | 3 | 34/34 | 8/8 |

Cloud réconcilie les deux profils avec Slang 12.1 et
Verilator 5.040. Une altération de ligne d'instanciation
est refusée sur chaque profil. Les comptes d'affectations
mesurent leur présence syntaxique dans la vue suivie.
La qualification inter-frontends porte sur les cinq
instances et leurs chemins. Les connexions restent au
niveau du signal et la fidélité sémantique des expressions
est distincte.

## #301 · Inversion binaire sous concaténation

Le site 708 du décodeur CVA6 contient un opérande
`~instr_i[15]` jusque-là refusé. Le nouveau contrat
compose la polarité par bit à largeur, signe et
domaine compatibles. Deux inversions s'annulent.
Les origines d'adresse et les constantes locales
gardent des identités distinctes. Les opérateurs
arithmétiques et les valeurs X/Z restent séparés.
L'adaptateur #295 garde son contrat figé et continue
de rapporter le refus historique.

L'oracle source fixe la position 7 inversée et
reconstruit les 32 coordonnées à la ligne 708.
Le banc indépendant vérifie tous les C.J du profil
RV32 étudié face à l'encodage ISA de JAL. Le bit
inversé y est toujours à 1 sur ce chemin. Une
fixture à données symboliquement libres, vérifiée
exhaustivement en binaire, distingue le complément
d'un remplacement par zéro et contrôle la double
inversion. Les résultats restent attachés à leur
site, leur configuration et leurs prémisses.

Cloud contrôle 2 048 entrées C.J sur le vrai décodeur,
et les 256 entrées de la fixture. La mutation qui
retire les polarités échoue sur les 256 entrées.
Le contrôle arithmétique reste refusé au niveau de
l'opérateur. Le premier essai avait présenté une borne
de déclaration différente dans ce contrôle, ce qui
provoquait un refus antérieur. Les deux déclarations
du contrôle négatif ont été rapprochées pour exercer
le refus voulu. Le nouvel adaptateur caractérise
51/51 de ces concaténations et reproduit exactement
les 50 cartes précédentes. Aucun statut historique
du graphe n'est promu.

## #302 · Phases et dernière écriture NBA

Le contrat lit les chemins d'un seul processus
`always_ff` déjà extraits par `register_flow`.
Il se limite aux écritures NBA scalaires, aux
gardes binaires résolues, aux lectures préfront
et aux événements isolés. Un changement de garde
avec horloge basse ne déclenche pas d'écriture.
Au front, le chemin actif doit être unique. La
dernière NBA de ce chemin détermine l'échantillon
postérieur. Un chemin sans écriture prévoit un
maintien local. L'échantillonnage et l'observation
du port restent distincts de la résolution du
dernier site dans le modèle.

Deux gardes indépendantes rendent la priorité
observable sur une fixture. Pour les deux états
initiaux et toutes les valeurs binaires des données
et des gardes, l'oracle compare l'attente, le front
montant, le front descendant, le reset asynchrone
et son relâchement. Les événements simultanés et
les liaisons manquantes doivent être refusés.
La priorité de plusieurs processus, les races,
X/Z, et le comportement complet du circuit restent
au-delà du contrat.

Cloud compare 32 situations et 160 paires de phases.
Huit entrées activent les deux gardes au front.
L'ordre de la dernière NBA est alors vérifié dans
le modèle et la valeur de Q concorde avec le banc.
Les mutations d'événement simultané et de valeur de Q
sont traitées respectivement comme refus et écart.

## #303 · Comparaison de quatre vues sur deux unités réservées

Le moteur est figé après le contrat #302. Réserver
`prim_onehot_mux.sv` (blob `16d377d63440dfcfbaa87cd77d4216c132cb6cd6`)
et `prim_edge_detector.sv` (blob `94b45cd7b86baca22865f155e405316fb9218c41`)
à la révision OpenTitan `fc1fb41c808f8d22a992c6e6240264126e4af788`.
Les questions concernent leur comportement local et
leurs limites. Le protocole est gelé avant lecture
des sources. Le barème est gelé avant l'inférence.

Pour chaque question, comparer le RTL numéroté, une
recherche textuelle littérale à une ligne de voisinage,
l'index ciblé, et cette même base avec les expressions
et positions du moteur. Donner les mêmes mots-clés
aux sélecteurs textuel et structurés. Les ancres
sont des lignes du même fichier. Chaque tâche garde
les quatre modalités, y compris les refus. Mesurer
la disponibilité des ancres requises avant inférence
et la séparer de l'exactitude, des citations, de
l'abstention et des coûts du modèle.

Réutiliser le modèle local calibré de la #297, les
mêmes plafonds, la même température et le format
de réponse typé. La graine commune est 303 et l'ordre
est mélangé de façon déterministe. Aucun cache de
prompt. Cet essai borné porte sur des vues fournies
en contexte, sur deux IP publiques, avec un modèle
et une répétition.

### Résultat de la comparaison

| Vue | Exactitude / 6 | Réponses exactes avec citations complètes | Tokens d'entrée |
| --- | ---: | ---: | ---: |
| RTL brut | 2 | 0 | 3 975 |
| Recherche textuelle | 2 | 0 | 1 864 |
| Index | 1 | 0 | 1 498 |
| Vue sémantique | 1 | 0 | 3 182 |

Le Cloud a rejoué les 24 sorties et obtenu un fichier
de scores identique. Pour chaque vue, les six réponses
sont terminées, les quatre questions résolubles ont
leurs groupes d'ancres visibles, et le cache est vide.
La présence des ancres mesure une disponibilité. Elle
ne qualifie pas le contenu associé à ces ancres.
Les deux questions sans donnée physique sont affirmées
dans chaque condition. Quatorze citations désignent
des ancres absentes. Le modèle donne la valeur avant
le front à la question sur la phase après NBA dans les
quatre vues. Ce pilote borne la conclusion à ces deux
profils, au modèle et aux paquets figés.
