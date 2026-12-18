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
