# H19 · Retrouver les conditions des écritures

## Contrat et référence du premier jalon

Le [pilote H18](h18-cva6.md) a mis en évidence une perte entre une
affectation bien localisée et les conditions qui la gouvernent. Conserver
les messages A, B, G et H, les notes et les résultats antérieurs intacts.
Les nouveaux contrôles portent sur les données de développement. Aucune
inférence, aucune consultation de la réserve, aucune sélection par question.

1. Identifier chaque affectation par la configuration, l'empreinte de
   population, l'instance élaborée et l'ordinal du recensement. Partir de
   toutes les affectations physiques du périmètre de G. Isoler les refus et
   les affectations continues, y compris les instances générées. Comparer
   la descente depuis les processus à une remontée indépendante depuis
   chaque écriture. Vérifier type de processus, coordonnées physiques et
   liste ordonnée des branches et des boucles. Conserver les cas sans garde.
2. Restituer les conditions vérifiées avec leurs branches, les alternatives
   de case et les en-têtes de boucle. Mesurer les absences et le coût de
   consultation. Un chemin lexical ne garantit ni activation ni exécution.
3. Déduire une priorité locale pour des processus complets sous hypothèses
   explicites, par construction générique. Vérifier les bornes, le sens de
   parcours et les refus. Vérifier le transfert et des mutants avant de
   proposer des comparaisons de modèles.

## Oracle figé avant le producteur

[Référence syntaxique](../scripts/h19_oracle.py) par remontée des parents
du texte analysé par slang 12.1.0. Les clés des sites et le frontal sont
communs aux deux méthodes. Elles séparent le calcul des chemins, sans
indépendance vis-à-vis d'une erreur commune du frontal ou du corpus.

| Périmètre G | Physiques | Refus | Continues | Processus | then | else | item | défaut | for |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CVA6 RV64, trois instances | 374 | 91 | 135 | 239 | 224 | 54 | 44 | 11 | 56 |
| CV32E40P, cœur élaboré | 3 800 | 369 | 1 042 | 2 758 | 2 583 | 2 341 | 3 424 | 107 | 0 |

La colonne Processus dénombre les écritures procédurales. À droite,
chaque couple écriture / ancêtre compte une fois, même si plusieurs
écritures partagent un ancêtre. Le zéro de CV32E40P concerne les boucles
procédurales des écritures physiques étudiées. Les boucles generate
restent distinctes.

Témoins manuels relevés sur les sources épinglées avant implémentation.

- CVA6 scoreboard S257, branche positive S254 puis boucle S255. Le retour
  de S201 est sous S195, S198, S199 et S200, dans cet ordre.
- CVA6 issue_read_operands O543 et O544, processus combinatoire O536,
  boucle O541 puis condition positive O542.
- CV32E40P LSU L124, premier item de L120, branche positive L122,
  premier item de L123. L194 est dans le else de L185 puis le then de
  L192 sous always_ff. L237 appartient au premier item de L233 puis aux
  deux branches négatives de L235 et L236.

Conserver les témoins d'inversion de polarité, de boucle déplacée, de
numéro d'item et d'instance. Rejeter les identités incohérentes et
signaler les formes non qualifiées. Aucune promotion vers le graphe
historique ni modification de l'oracle des questions.

## Premier jalon · chemins mesurés

L'oracle 3bd2200 a été figé avant [la descente](../rtlprep/native_control.py).
Pour chaque contrôle, celle-ci visite les sous-arbres d'action du modèle
élaboré. Elle associe l'objet affectation à son processus et à ses branches.
Le [contre-calcul](../scripts/h19_paths.py) compare les **4 174** clés et
chaque chemin, y compris les listes vides. Accord sur les 374 et les 3 800
sites physiques du tableau, 389 et 8 455 liens respectivement. Les 460
refus de la livraison d'origine restent séparés. Une construction hors
grammaire, par exemple repeat, produit une limite explicite. L'analyse
ne déduit aucune priorité de l'ordre des ordinaux.

Le premier test du case à défaut intermédiaire supposait les deux ordres
identiques. Échec sur le quatrième site. Slang visite les items ordinaires
avant le défaut. Le test conserve le résultat lexical attendu, vérifie
séparément la permutation native et reconstruit l'ordre écrit par tri des
coordonnées. Le contrôle par identifiant élaboré reste inchangé.

Rejouer depuis la racine du dépôt, avec les cinq archives épinglées du
[lot 3](lot3-hybride.md) sous RAPPORTS et les deux sources officielles.
Remplacer les noms en majuscules par les chemins locaux.

```sh
python -m scripts.h19_paths RAPPORTS CVA6 cva6-rv64
python -m scripts.h19_paths RAPPORTS CV32 cv32e40p
python -m pytest -q tests/test_h19_paths.py
```

Le contrôle porte ici sur l'identité des ancêtres et des bras. Leur texte,
l'événement déclencheur et l'exécution nécessitent des contrôles distincts.

## Deuxième jalon · contrat de restitution

Avant extraction, fixer le contrôle des en-têtes sur les mêmes deux
périmètres. Relire les tokens physiques, vérifier les bornes, conserver
les branches négatives et qualifier le défaut par la liste entière des
étiquettes dans l'ordre écrit. Restituer les contrôles vérifiés pour une
ou plusieurs écritures d'une même instance. Un refus ne devient jamais
une écriture inconditionnelle. Le texte restauré reste un complément
séparé et consultable de G. Mesurer aussi son coût si on l'ajoute partout.

Attentes CVA6 par inspection du RTL et des paramètres élaborés, avant
calcul du domaine des boucles. Les treize en-têtes commencent à zéro
avec incrément unitaire et borne supérieure exclue. S137 et S242
parcourent 2 ports de commit, S153 et S170 un port d'émission, S187 et
S255 huit entrées, S195 cinq retours. O537 parcourt huit entrées, O541
cinq retours, O585, O748, O832 et O863 un port d'émission. S242 utilise
un entier signé. La borne du comparateur converti reste positive.
S257 exige la garde flush_i en plus de la boucle, O543 le test de
validité et l'absence d'exception. Les témoins LSU du premier jalon
vérifient le transfert. Aucun calcul de satisfiabilité des conditions.

Pour mesurer G indépendamment du nouveau rendu, reprendre les ancres
directes H16 et les lignes du complément source. Compter une condition
candidate seulement si chaque ligne de son en-tête et, pour case, des
étiquettes est repérable. Une ligne repérée peut contenir un autre site.
Ce critère ne certifie pas l'association au bon bras. Distinguer une
ligne absente selon ce critère et une information non déductible. Ne pas
reclasser les annexes de H, qui portent des règles propres.

## Deuxième jalon · consultation et coût

Plan d4e5996. Le [lecteur Python](../rtlprep/control_text.py) vérifie
chaque fragment contre les tokens et les octets du fichier épinglé. Une
requête part de l'instance et de l'ordinal d'écriture. Les chemins
partagent leurs en-têtes sans confondre les bras. Les intervalles
complets restent consultables dans `headers`, en coordonnées de tokens.
Pour case, les étiquettes sont rendues dans l'ordre du texte avec les
qualificateurs et le modificateur éventuel. Le domaine de boucle reste
nominal, sous progression normale. Un incrément non reconnu, une borne
dynamique ou un risque de rebouclage non signé laisse le domaine inconnu.

```sh
python -m scripts.h19_headers RAPPORTS CVA6 cva6-rv64 --instance cva6.issue_stage_i.i_scoreboard --slots 550
python -m scripts.h19_headers RAPPORTS CVA6 cva6-rv64 --ranks RANGS
python -m scripts.h19_headers RAPPORTS CV32 cv32e40p --ranks RANGS
```

La première commande remonte de l'écriture S257 à always_comb S164, au
bras positif de `if (flush_i)` S254 puis au `for` S255, de 0 à 7 inclus.
Le corps officiel et son écriture restent dans les sources et G. O543 et
O544 partagent la boucle de cinq ports puis le test de O542. Les treize
domaines CVA6 ont concordé avec la référence. Vérification du texte de
tous les chemins par relecture des intervalles dans le RTL.

| Périmètre | Écritures procédurales | Au moins un en-tête non repéré dans G | Avec tous les en-têtes vérifiés à la demande |
| --- | ---: | ---: | ---: |
| CVA6, trois instances | 239 | 164 | 239 |
| CV32E40P, cœur | 2 758 | 2 128 | 2 758 |

Le [calcul](../scripts/h19_headers.py) donne sur CVA6 205/278 liens if,
55/55 liens case et 56/56 liens for dont l'ensemble des lignes requises
n'est pas directement repéré dans G. Sur CV32E40P, respectivement
1 224/4 924 et 3 531/3 531, sans for dans ce périmètre. Ces décomptes de
liens se recouvrent par écriture. 29 processus CVA6 sans en-tête physique
admis restent hors des chemins sélectionnés. Les 460 refus antérieurs
restent distincts. Aucune conclusion sur l'exécution ni sur un progrès
des réponses du modèle.

| Tokens locaux cl100k_base, corps seuls | G | G et tous les contrôles | Surcoût |
| --- | ---: | ---: | ---: |
| CVA6 | 22 018 | 30 701 | +39,44 % |
| CV32E40P | 231 828 | 350 552 | +51,21 % |

L'ajout du seul contexte de S257 à G donne 22 201 tokens (+183).
Ce chiffre suppose l'écriture déjà localisée. La recherche, la génération
des vues et les échanges d'un agent restent à mesurer. Garder la
consultation à la demande avant de tester une annexe systématique.
Le grand corps CV32E40P est un coût de sérialisation hors ligne. Aucune
hypothèse sur son admissibilité par une API.

Trois case du décodeur CV32E40P ont d'abord été refusés. Le lexer
autonome segmente certains chiffres basés autrement que le parseur
(`5'b110??`, `12'h7b2`). La réconciliation est limitée aux fragments
contigus du même token de chiffres basés et conserve les comparaisons
d'octets. Un test dédié protège aussi le mot `inside` après la parenthèse.
Un second échec sur un exemple synthétique provenait du classement de
`+=` comme écriture physique simple dans le montage de test. L'exemple
vérifie désormais son refus explicite conformément au contrat historique.

## Troisième jalon · contrat de généralisation de H

[Oracles indépendants](../scripts/h19_miters.py) fixés avant le compilateur.
Extraire des processus combinatoires **entiers**, à affectations bloquantes,
avec valeurs par défaut et conditions binaires. Déduire l'ordre à partir
des instructions élaborées et des itérations, jamais d'un nom de signal
ou de la valeur numérique supposée gagnante. Rattacher chaque alternative
à son écriture et à ses tests. Rejeter les lectures des sorties du bloc,
les appels, les sélections ou conversions non justifiées, les bornes
ambiguës, les écritures manquantes et l'absence de valeur par défaut.

- CVA6 O536–547, ancienne référence du lot 4. Le dernier port admissible
  remplace la valeur et impose la validité à la même adresse. Garder les
  huit entrées de 64 bits, cinq ports, exceptions et valeurs de repli.
- CVA6 S277–280, le flush impose zéro au pointeur d'émission malgré le
  choix dynamique préalable. Ne pas confondre ce bloc avec S257 ou S275.
- CV32E40P controller L1393–1430, les trois sélecteurs partent du banc de
  registres. EX l'emporte sur WB. Le désalignement force A sur EX, B sur
  le banc et empêche le forçage multicycle de C, sans annuler sa sélection
  précédente. Dix entrées binaires locales.
- Test de transfert inédit, boucle décroissante de trois ports renommés.
  L'indice admissible le plus faible l'emporte. Sinon conserver le défaut.

Comparer dans le même montage le fragment RTL, une référence manuelle
et les équations produites. Prévoir simulation exhaustive des trois petits
espaces, 8 192 vecteurs dirigés du lot 4 et preuve SAT binaire locale avec
mutant par montage. Les conflits entre processus, les états X/Z et
l'atteignabilité processeur sont exclus. Cette expérience vérifie la
génération d'une règle, sans requalifier rétroactivement les réponses H18.

## Troisième jalon · règles générées et contrôlées

Plan 3988627. Le [compilateur](../rtlprep/local_priority.py) reçoit des
processus entiers et un instantané authentifié. Il redescend les
instructions, vérifie les chemins et les symboles puis développe chaque
boucle dans son sens effectif. Pour chaque cible et chaque cellule, la
dernière écriture admissible a priorité. Chaque condition inclut le bras
parcouru et, si nécessaire, le test d'adresse. Les événements portent
l'indice, l'ordinal d'écriture et un lien vers la ligne RTL. La projection
ne prédit ni l'arrivée d'une transaction ni les collisions réalisables.

La grammaire accepte des expressions binaires pures non signées, les
copies de mêmes largeurs, sélections bornées, champs, constantes,
opérateurs logiques et binaires explicitement pris en charge, if/else
ordinaires et boucles unitaires non imbriquées de 1 à 256 itérations.
Elle exige une affectation inconditionnelle initiale par cellule,
refuse les lectures des sorties du bloc, les appels et les conversions
non qualifiées. Les domaines du deuxième jalon ne suffisent donc pas à
faire accepter un processus. Les processus avec case, les NBA et les
écritures partielles non traitées restent hors de ce compilateur.
Les contrats historiques H relatifs aux registres restent séparés.

| Bloc | Sites | Événements candidats développés | Cellules | Stimuli simulés | Mutant réfuté |
| --- | ---: | ---: | ---: | ---: | --- |
| CVA6 forwarding | 4 | 26 | 16 | 8 192 | parcours des ports inversé |
| CVA6 pointeur d'émission | 2 | 2 | 1 | 256 | polarité du flush inversée |
| CV32E40P contrôleur | 12 | 12 | 3 | 1 024 | EX et WB permutés |
| Transfert décroissant | 2 | 4 | 1 | 2 048 | parcours des ports inversé |

Les quatre obligations SAT combinatoires binaires sont satisfaites pour
toutes les entrées libres des montages réduits. Chaque obligation compare
sur la même entrée le bloc RTL à l'oracle manuel et aux équations
produites. Quatre contre-exemples VCD ont été obtenus sur les mutants.
Chaque entrée SAT a été rejouée avec le montage original et sa variante.
Les quatre variantes violent l'équation générée, les originaux concordent.
11 520 vecteurs positifs, dont 8 192 dirigés avec Verilator et les trois
petits espaces exhaustifs avec Icarus. Le cas décroissant choisit le
plus petit indice admissible, le forwarding du CVA6 le plus grand.
Ces quatre témoins sélectionnés ne mesurent pas la couverture générale
des processus ni la performance d'un LLM.

Rejeu depuis les mêmes sources, avec un dossier de sortie inexistant.

```sh
timeout 500 python -m scripts.h19_check RAPPORTS CV32 CVA6 SORTIE
python -m scripts.h19_explain RAPPORTS CVA6 cva6-rv64 cva6.issue_stage_i.i_issue_read_operands 792 fwd_res 3
python -m scripts.h19_explain RAPPORTS CV32 cv32e40p cv32e40p_core.id_stage_i.controller_i 1189 operand_c_fw_mux_sel_o 0
```

[Montages et exécution](../scripts/h19_check.py). Yosys 0.71+50 avec
slang, Verilator 5.040 et Icarus. Empreinte SHA-256 du reçu local
`evidence.json` avec empreintes des entrées des contre-exemples
`5262dba394489fae01f44b04036165c60292027284265cd3784cafba14094146`.
Un autre solveur peut choisir d'autres contre-exemples valides.
Les sommes de contrôle des fichiers d'entrée permettent de dissocier
cette variation d'une modification des montages.

### Restitution des règles et résultat négatif sur les petits blocs

Le développement ddeb710 produit une explication par cellule. Pour
demander l'ensemble du processus, omettre la cible et l'indice.

```sh
python -m scripts.h19_explain RAPPORTS CVA6 cva6-rv64 cva6.issue_stage_i.i_issue_read_operands 792
python -m scripts.h19_size SORTIE RANGS
```

[Regroupement](../rtlprep/priority_display.py) par écriture contiguë
dans l'ordre de priorité. Par exemple, pour le forwarding le lecteur
examine 4, 3, 2, 1, 0 puis le défaut. Pour le circuit décroissant il
examine 0, 1, 2 puis le défaut. Le texte contient les empreintes, les
coordonnées, les tests, les adresses et les valeurs. Le décodeur
redéveloppe chaque groupe et compare tous les événements à la règle
vérifiée. Si la substitution d'un indice touche une constante, la
comparaison refuse ce regroupement et garde les lignes individuelles.
La réversibilité porte sur les alternatives ordonnées des cibles.
Les chemins sources détaillés restent dans le contrat JSON associé.

| Tokens cl100k_base hors ligne | Toutes les fiches par cellule | Règle de processus regroupée |
| --- | ---: | ---: |
| CVA6 forwarding | 6 456 | 380 |
| CVA6 pointeur | 97 | 244 |
| CV32E40P sélecteurs | 627 | 676 |
| Boucle décroissante | 133 | 226 |

Cette comparaison locale inclut la répétition des légendes des fiches et
le coût des empreintes dans le rendu regroupé. Elle ne mesure aucune
économie face au RTL brut ou ciblé. L'annexe H historique ajoutait 224
tokens au corps de G pour le forwarding, avec une présentation spécialisée.
Le regroupement générique est plus long dans ce cas. Le maintien des deux
modes permet d'étudier l'effet de la granularité. Aucun aiguillage
automatique. La recherche d'une cible et le coût complet restent ouverts.

Suite proposée, mesurer les refus sur un ensemble de processus choisi
indépendamment des exemples admissibles, puis confronter sur des cas
inédits les sources brutes, le ciblage B et les vues avec consultation.
Préserver la réserve du lot 7. Aucune conclusion sur la récupération
des deux faits manquants de H18 par un LLM avant une nouvelle expérience.
