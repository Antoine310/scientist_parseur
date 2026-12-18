# H12 · Priorités entre contrôleur et frontend sur CVA6

## Préenregistrement avant collecte

Même checkout officiel et configuration RV64 que H11. Douze questions
en six paires de scénarios de trois à cinq fronts. Un seul circuit et des
stimuli injectés aux interfaces. Les deux membres partagent le contexte
et diffèrent par une intervention contrôlée. Les 48 fronts par vue ne
sont pas indépendants. Inclure les conflits même non atteignables par ISA.
Aucune ligne de réponse transmise au moteur comme paramètre de sélection.
Comparer sur Terra medium, une requête isolée par cas et vue, ordre ABCD
tournant. A fichiers entiers, B ciblage lexical renforcé avec processus
entiers, C liaisons et écritures directes, D relations et gardes, avec le
même complément de source consommateur en C et D. Comparer les coûts,
traces et citations sur les douze cas et les succès communs. Tout format
invalide, refus ou troncature reste dans le dénominateur sans crédit.
Test exploratoire de familles publiques, pas de réutilisation de H10.
Comptage fournisseur obligatoire, maximum 110000 tokens d'entrée et 2048
de sortie. Plafonds respectifs 0,44 USD pour le premier quadruplet inclus
puis 3,10 USD, soit moins de 4 EUR avec la provision H11, sous le plafond
de 4,50 EUR. Aucun renvoi sur transport incertain. Revoir avant collecte
en cas de divergence entre oracle et simulation.

Les sept colonnes sont le flush IF, la redirection commit, les deux kills
cache, l'adresse demandée avant front, puis npc_q et speculative_q après
front. Mesurer aussi la réussite de chaque trace complète avec quatre
lignes exactes dans un ordre fixé. Le modèle ne voit pas le corrigé.
La récurrence indépendante privilégie la première condition satisfaite
par priorité décroissante, à l'inverse des écritures successives du RTL.

## Contrôle local avant émission

Sur le checkout 742dc82a0c706e0a3bfb98b709fd3ee06d50d12a,
scripts.h12_sim vérifie les empreintes des trois sources et instancie
controller. Il reprend telles quelles les lignes 306, 316, 319, 327,
353–413 et 435–436 du frontend. Registres initialisés localement hors
reset, événements d'entrée imposés. Horloge et connexions reproduites
dans le banc, pas d'élaboration du CPU complet. Stimuli et vérifications
partagent le même encodage de scénario. Les quatre citations sont vérifiées
séparément par lecture des sources. 336 valeurs conformes sous Verilator
5.040. Trois avertissements WIDTHTRUNC des packages de configuration.

Depuis le dépôt avec R le checkout et D un répertoire temporaire, en Bash

```bash
python -m scripts.h12_sim "$R" >"$D/h12.sv"
verilator --binary --timing -j 4 -Wno-PINMISSING -Wno-fatal --top-module h12 --Mdir "$D/obj" "$R"/core/include/{config_pkg,cv64a6_imafdc_sv39_config_pkg,build_config_pkg,riscv_pkg,ariane_pkg}.sv "$R/core/controller.sv" "$D/h12.sv" >$D/sim.log 2>&1
"$D/obj/Vh12"
```

## Messages figés

Utiliser scripts.h11_search.snapshot sur les deux rapports vérifiés et
le checkout H11, puis scripts.h12_messages.messages. Les SHA-256 UTF-8
sont dans benchmarks/h12/plan.json, n est le comptage local cl100k_base.
48 messages uniques, 192/192 ancres présentes après contrôle des lignes.
La présence des ancres ne suffit pas à démontrer la fidélité des conditions.

Les trois noms de nets, le registre et l'instance du consommateur sont
connus. A livre les trois fichiers entiers retrouvés. B étend les
résultats du chercheur H11 aux processus always_comb et always_ff
par indentation et sinon à deux lignes de voisinage. Même expansion
lexicale côté consommateur pour B, C et D à partir des cibles locales
et de deux dépendances explicitement retenues, is_mispredict et
speculative_d. Ce complément, commun et spécifique au problème, est
nécessaire car le rapport de sites ne contient pas toutes les écritures
du frontend. Aucun numéro de ligne de corrigé dans la sélection.
C et D réutilisent net_context sur les trois nets. D ajoute les gardes
et polarités disponibles. B peut récupérer davantage de contexte.
Ce protocole n'isole pas le format à information constante.

Première estimation locale A 444562, B 52162, C 30406, D 36646
tokens d'entrée cumulés. Temps indicatifs de constitution par vue sur
instantané chargé hors complément local commun, environ 202, 203, 2 et
1 ms. Les coûts de construction de l'instantané ne sont pas inclus.
Les tarifs standard courts revérifiés sont 1 et 5 USD par million de
tokens d'entrée et sortie. Maximum estimé 1,056 USD si toutes les
sorties atteignent 2048 tokens, sous réserve du comptage réel.

## Pilote et vérification avant le bilan

Terra 6.1, API Responses standard, medium, store=false et aucun outil.
Les quatre premiers appels distincts du premier scénario sont inclus
une seule fois. Quatre traces et citations correctes. Coût calculé
0,049986 USD. Les quatre sorties comptent respectivement 141, 140,
223 et 126 tokens. Aucune adaptation au score du pilote. Une erreur
d'arité lors de la lecture locale du registre a été corrigée avant la
suite, sans modifier la collecte ou les données.

Rejeu depuis le dépôt, sans réseau, avec les rapports H11, le checkout
officiel, le paquet js-tiktoken-1.0.21.tgz épinglé et les registres
privés par essai (db suivi de l'indice et de la vue, fichier count associé).

```bash
python -m scripts.h12_verify "$REPORTS" "$R" "$RANKS"
python -m scripts.h12_audit "$REPORTS" "$R" "$REGISTRES" pilot
```

Le contrôle sur les 48 messages recompte les tokens locaux et vérifie
l'identité des lignes, la présence des références et les empreintes.
A 2846 lignes, B 323, C 153, D 164 par message, hors notes et consignes.
La couverture des citations n'implique pas que C puisse établir le rôle
des gardes. En mode all, l'audit relit les douze quadruplets et échoue
en cas de reçu manquant ou de dérive. La CI publique n'appelle pas Terra.
