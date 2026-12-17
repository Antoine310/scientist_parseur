# 7R — Coût d'une recherche entre modules

## Contrat avant mesure

Question structurelle. Pour deux ports nommés d'instances différentes,
retrouver le signal partagé et localiser les raccordements et les
affectations physiques disponibles aux extrémités. Adresses et fichiers
pertinents connus des trois méthodes. Aucune question ne donne le nom
du fil intermédiaire en plus des deux ports. Les homonymes peuvent
cependant le révéler. Ce corpus de cas positifs ne mesure pas les refus.

Dénominateur fixé sur les archives #435. Joindre les sorties avec
écrivains et les entrées avec lecteurs de #408 par identité du symbole
parent dans une même instance, hors rebouclage sur un même enfant.
135 paires attendues en CVA6 RV64. Ne déduire aucune influence des
extrémités structurelles. Ces sites ont les limites de #405.

Mesurer séparément le message avec les fichiers entiers, les lignes
contenant un des identifiants de port, ces lignes avec deux voisines de
chaque côté, et les lignes extraites par RTLPrep (raccordements et toutes
les affectations admises aux extrémités). Même sérialisation des lignes
numérotées, chemins, question et identités des ports. Aucune sélection
en fonction du gain. Comparaisons appariées avec le témoin lexical
uniquement si toutes les lignes requises sont présentes. Donner aussi
le nombre de cas incomplets, les égalités, pertes et doublons physiques.
En complément, plafonner l'interprétation en mesurant la déduplication
des contextes de toute la série, sans répéter la question.

Oracle de localisation ciblé indépendant des graphes, vérifié manuellement
sur core/cva6.sv et les modules concernés. Chemin 1, csr_regfile_i.halt_csr_o
vers controller_i.halt_csr_i via halt_csr_ctrl (1227, 1407), écrit ligne
2826 de csr_regfile.sv et lu ligne 257 de controller.sv. Chemin 2,
controller_i.halt_o vers i_frontend.halt_i via halt_ctrl (1410, 719),
écrit ligne 257 de controller.sv et lu ligne 406 de frontend/frontend.sv.
Ne pas confondre avec l'autre halt_i ligne 1161. Les deux questions
peuvent ensuite être composées. Une question sur la valeur finale de
npc_d nécessitera en plus les gardes et priorités, notamment le debug.

Unités hors ligne cl100k_base épinglé #407. Coût d'entrée textuel
uniquement. Sans inférence, sortie et total sont inconnus. Dans les
résultats API publier entrée, sortie (raisonnement inclus) et somme,
par modèle et condition, puis coût et qualité. Inclure les échanges
intermédiaires si l'agent consulte des outils. Le coût de construction
de l'index et un scénario de réutilisation sont à isoler.
