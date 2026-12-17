# Objectif 8 — Rendre les connaissances RTL accessibles et intelligibles

Prolongement de la [proposition Q0–Q7](https://github.com/Antoine310/scientist_parseur/blob/280c58206b105bce2db1bf2b8127ec690d75dc64/docs/roadmap-consultation-llm-2026-12-15.md)
et de son [état de l'art](https://github.com/Antoine310/scientist_parseur/blob/280c58206b105bce2db1bf2b8127ec690d75dc64/docs/etat-art-2026-12-15.md).
La PR #418 reste distincte. Aucune reproduction de hdl-kgraph revendiquée.

## Critères et expériences

1. Accessibilité. Retrouver les candidats depuis un nom sans connaître
   fichier, ligne ou ordinal. Mesurer rappel des faits nécessaires,
   ambiguïtés, refus et étapes de consultation.
2. Intelligibilité. Comparer à faits constants les lignes et les relations
   explicites avec leur provenance. Puis isoler l'apport des gardes, des
   priorités qualifiées et des transitions. Garder la distinction entre
   présence, fidélité, influence, observation et preuve.
3. Efficacité. À qualité comparable mesurer entrée, sortie, total,
   raisonnement déclaré inclus dans la sortie, latence, coût de construction
   amorti et coût de tous les appels, y compris les échecs. Rapporter aussi
   les pertes par question et les dispersions sur répétitions.

[7T](https://github.com/Antoine310/scientist_parseur/pull/438#issuecomment-7805445353)
donne 50 795 tokens totaux en V et 28 128 en R hybride. La sortie passe
de 4 457 à 5 302. Sur Terra 6b seul, le compteur de raisonnement passe de
218 à 597. Ces observations motivent une expérience. Elles ne démontrent
ni une reconstruction mentale particulière ni un effet causal du format.
Les questions 7S restent un jeu public de développement. Préenregistrer
une réplication sur cas indépendants avant toute conclusion scientifique.

## Premier contrat Q1–Q2, avant implémentation

Une vue commune en lecture seule sur les six rapports ports, crossings,
delivery, chains, branches et scopes de même configuration et population.
Deux entrées, nom exact du signal parent ou nom de port enfant. Rendre les
homonymes et les refus, puis tous les sites d'écriture et lecture connus
à une traversée de port. Lier les gardes if qualifiées à chaque site,
avec polarité et source. Retourner une page bornée, identité de l'instantané,
nombre connu, suite et limites. Même résultat logique Python, CLI et MCP.

Oracle CVA6 manuel dans core/cva6.sv. halt_ctrl relie controller_i.halt_o
ligne 1410 à i_frontend.halt_i ligne 719 et commit_stage_i.halt_i ligne
1161. Ne pas joindre halt_frontend. Le consommateur npc_d du frontend
ligne 406 a une garde positive set_pc_commit_i ligne 405. Tester aussi
des homonymes, un port refusé, les pages et les dérives de population.
Réconcilier toutes les connexions #408 sur les deux configurations.
Aucune relation temporelle ou priorité déduite du seul opérateur.
