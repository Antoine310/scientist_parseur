# Lire les trois représentations du lot 7

Une même question, les mêmes trois fichiers entiers, les mêmes valeurs
d'entrée. Qu'est-ce qui change quand on ajoute l'index puis les relations ?
Le [petit circuit public](../scripts/lot8_example.py) permet d'ouvrir les
trois messages tels qu'ils seraient présentés à un lecteur. Il a été
créé après le gel de la réserve et ne fait partie d'aucune mesure du lot 7.

## La question

> Pourquoi la deuxième demande ne change-t-elle pas y ? Donner la trace.

Après un front de reset synchrone, présenter successivement les octets
13, 23, 21, 0, 29, 39, 38 et 37. Observer y après chaque front montant
utile. Dans les trois vues, les clés `format`, `question`, `words` et
`rtl` sont identiques. Les fichiers sont intégralement fournis en texte
découpé par ligne et numéroté. Les fins de ligne physiques ne sont pas
encodées. L'utilisateur n'indique ni fichier à consulter ni ligne réponse.

| Vue | Ce que le lecteur reçoit | Ce qu'elle aide à retrouver | Tokens de l'exemple |
|---|---|---|---:|
| RTL brut numéroté, `raw` | Question, consigne, entrées et fichiers | Opérateurs, sélection de bits, gardes et ordre des instructions | 553 |
| RTL + index, `index` | Tout le précédent et l'inventaire élaboré | Définition d'un module, instance exacte, port, direction, type et emplacement | 1 811 |
| RTL + index + graphe, `edges` | Les deux précédents et les dépendances directes | Producteur, port traversé, consommateur et nature du lien | 2 660 |

Comptage cl100k_base hors enveloppe de transport. Les volumes incluent
le JSON sérialisé et toutes les consignes. Comparer les coûts à l'intérieur
de cet exemple. Pour les 72 questions de la réserve, consulter le
[bilan du lot 7](lot7-reserve.md) et les [marges du lot 8](lot8-aiguillage.md).

## 1. RTL brut · lire les conditions

Ces extraits sont tirés des fichiers complets de la première vue.
Les colonnes de gauche indiquent les numéros de ligne.

```text
system.sv
3   logic accept;
4   bridge u_gate(.request(d[0]), .stall(d[1]), .grant(accept));
5   receiver u_dst(.clk(clk), .rst(rst), .load(accept),
6                  .payload(d[7:2]), .value(y));

bridge.sv
2   assign grant = request && !stall;

receiver.sv
3   always_ff @(posedge clk) begin
4     if (rst) value <= '0;
5     else if (load) value <= payload;
6   end
```

Le lecteur repère que le bit 0 demande une écriture et que le bit 1
la bloque. Il doit suivre trois noms du même trajet, `grant`, `accept`
et `load`, dans les deux instances. Toutes les lignes de cette question
restent disponibles, y compris les conditions qui changent la conclusion.

## 2. RTL + index · retrouver la bonne instance

L'index de cette élaboration contient trois modules, trois instances
en comptant le sommet, et treize signaux. Par exemple, la liste
`index.signals` contient cet objet pour l'entrée du récepteur.

```json
{"instance_path":"system_top.u_dst","name":"load","kind":"Net","type":"logic","source":{"file":"receiver.sv","line":1,"column":39}}
```

La déclaration de `load` est donc dans `receiver.sv` à la ligne 1.
Le branchement à `accept` se lit ailleurs, dans `system.sv` à la ligne 5.
L'index permet de distinguer des ports homonymes dans des instances
différentes. Il faut encore retrouver la connexion et sa logique.

## 3. RTL + index + graphe · suivre les relations

La troisième vue ajoute 14 arêtes et leurs repères. Voici le parcours
de contrôle reconstitué à partir de cinq d'entre elles. Le préfixe
commun `system_top.` est omis pour la lecture.

```text
u_gate.stall  ── data ────────► u_gate.grant   bridge.sv:2
u_gate.grant  ── port_output ─► accept         system.sv:4
accept        ── port_input ──► u_dst.load     system.sv:5
u_dst.load    ── control ─────► u_dst.value    receiver.sv:5
u_dst.value   ── port_output ─► y              system.sv:6
```

Le lien de contrôle porte `sequential=true`. Une autre arête de type
`event` pointe sur le front montant. Le graphe indique où vérifier
la condition, sans dire à lui seul si le blocage est actif, quel bit
de d intervient ou si une écriture a eu lieu. Le JSON livré contient
les arêtes directes, les compteurs, les avertissements et les limites.
Le parcours dessiné ici a été assemblé pour l'explication.

## Réponse et contre-exemple

| Front utile | d | Demande | Blocage | Donnée | y après le front |
|---:|---:|---:|---:|---:|---:|
| 1 | 13 | 1 | 0 | 3 | 3 |
| 2 | 23 | 1 | 1 | 5 | 3 |
| 3 | 21 | 1 | 0 | 5 | 5 |
| 4 | 0 | 0 | 0 | 0 | 5 |
| 5 | 29 | 1 | 0 | 7 | 7 |
| 6 | 39 | 1 | 1 | 9 | 7 |
| 7 | 38 | 0 | 1 | 9 | 7 |
| 8 | 37 | 1 | 0 | 9 | 9 |

**À la deuxième demande, les deux bits de commande valent 1.**
La négation de `stall` met `grant` à 0. Le registre conserve donc 3
malgré la donnée 5. Au troisième front, le blocage disparaît et 5 est écrit.

Remplacer uniquement `request && !stall` par `request && stall`.
L'index et le graphe projeté restent identiques. Les trois messages
complets changent grâce au RTL. Le rapport détaillé `expressions` du
moteur, extérieur à ces ajouts, restitue `LogicalAnd` avec un opérande
`LogicalNot` dans le premier circuit et le signal direct dans le second.
La trace du second devient `[0, 5, 5, 5, 5, 9, 9, 9]`.

Le [banc et l'oracle arithmétique](../scripts/lot8_example_check.py)
rejouent les 64 états précédents, les 256 octets et les deux valeurs
du reset sur chaque version. Un front de préparation spécifique à chaque
circuit charge le même état avant chaque transition. Icarus et Verilator
retrouvent les deux traces et concordent avec l'oracle sur 32 768
transitions binaires par version. Les versions diffèrent sur 8 064
transitions, toutes hors reset. L'écart correspond à deux commandes,
64 états et 63 données différentes de l'état. Ce contrôle local ne
couvre ni X/Z ni un processeur. Il ne mesure pas la réussite d'un LLM.

## Ouvrir les messages

Depuis la racine avec les outils épinglés, les trois premières commandes
affichent chacune un JSON complet. La dernière simule les deux versions.
Le drapeau `--reverse-stall` permet aussi d'afficher chaque version modifiée.

```bash
python -m scripts.lot8_example raw | python -m json.tool
python -m scripts.lot8_example index | python -m json.tool
python -m scripts.lot8_example edges | python -m json.tool
python -m scripts.lot8_example edges --reverse-stall | python -m json.tool
timeout 240 python -m scripts.lot8_example_check
```

## Distinguer les représentations déjà étudiées

| Nom dans les essais précédents | Ce que le modèle consulte |
|---|---|
| R0, RTL complet | Tous les fichiers du périmètre choisi. Celui-ci peut être un petit groupe de fichiers ou une configuration plus large. |
| R1, RTL ciblé | Extraits sélectionnés dans les sources, par exemple un voisinage lexical ou des processus entiers. La recherche et les omissions éventuelles comptent. |
| R2, JSON explicite | Faits RTLPrep nommés un à un, avec leur provenance et leurs limites. |
| R3, JSON compact | Faits factorisés par colonnes avec un schéma de lecture commun. |
| R4, table | Une ligne par enregistrement, colonnes et légende partagées. H17 remplace le corps RTL par les tables H15 dans un périmètre commun. |
| R5, texte structuré | Faits rendus avec une syntaxe textuelle régulière et un lecteur de contrôle. |
| R6, graphe relationnel | Extrémités factorisées et liens entre elles. Le graphe ajouté au RTL dans le lot 7 suit une projection différente. |
| R7, AST et flux de données | Arbres de syntaxe et circulation des valeurs. Fidélité des expressions à qualifier selon le contrat. |
| R8, résumés hiérarchiques | Informations regroupées par module et instance. Composition à qualifier. |
| R9, hybride | Faits et passages RTL sourcés pour les compléter. Le [lot 3](lot3-hybride.md) examine le retour aux sources. |
| R10, consultation progressive | L'agent demande des compléments par étapes, par exemple via MCP. Les appels et reprises font partie du coût. |
| R11, choix adaptatif | Hypothèse de sélection entre vues, suspendue aux résultats d'O8-J. |

Les identifiants R sont ceux du [plan des formats](objectif-8-representations.md).
Ils ne désignent pas douze produits disponibles. Les lettres A à D sont
locales à chaque expérience. Dans [H12](h12-cva6.md), A livre les fichiers
entiers, B cible les processus, C livre des extraits et liaisons et D les
enrichit avec des relations et gardes disponibles. Le contexte commun
ajouté côté consommateur reste spécifique à cette expérience. Un gain de D
sur B ne se transpose pas directement à l'ajout du graphe au RTL intégral.
