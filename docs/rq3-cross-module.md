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

## Mesures locales

Les rapports crossings, ports, chains et delivery de la CI 49944507902
sont reliés par identifiants de configuration et de population. Réutiliser
la composition #413 via native_twoports puis contrôler les paires par nom
de signal et les extrémités par #405. Le contrôle réutilise les symboles
des extrémités de #408. Il vérifie les raccordements nommés dans le RTL
et les deux oracles ci-dessus, sans fournir un recensement indépendant de
tous les ports du CPU. Les lignes multi-lignes sont conservées en entier.

| Témoin | Complets / 135 | Entrée témoin | Entrée RTLPrep | Économie |
|---|---:|---:|---:|---:|
| Fichiers entiers numérotés | 135 | 5 682 473 | 59 905 | 98,9 % |
| Noms de ports | 60 | 27 216 | 17 559 | 35,5 % |
| Noms avec voisinage ±2 | 112 | 160 740 | 44 746 | 72,2 % |

Dans chaque sous-ensemble comparable, le coût d'entrée estimé baisse
pour chaque paire. Les 75 et 23 cas incomplets restent non comparés.
Les ensembles de lignes physiques sont au nombre de 134. Les requêtes
individuelles répètent beaucoup de contexte. Une seule union des lignes
sans question donne 391 924 tokens pour les fichiers, 40 424 et 81 198
pour les recherches lexicales et 23 691 pour RTLPrep. Les unions lexicales
ne garantissent pas la même couverture. Les documents longs peuvent
dépasser le contexte d'un modèle. Le gain face à des fichiers entiers
dépend de ce scénario, peu représentatif d'un agent disposant de grep.

Sur les deux chemins de halt, le témoin par identifiant donne
198 puis 213 tokens, RTLPrep 176 puis 181. Le second port halt_i en
ligne 1161 n'est pas celui du frontend. Cette tâche fournit les adresses
et les fichiers, donc exclut le coût de leur découverte. RTLPrep sert
ici à sélectionner des lignes sources, sans transmettre le graphe.
Le critère de complétude est relatif aux lignes sélectionnées par le moteur.
Aucune qualité de réponse ni économie API réelle n'est acquise sur CVA6.

Reproduction dans le job CVA6, étape Compare CVA6 sibling port context
offline. Le rapport rq3-cross-module.json contient les adresses, les
lignes, les compteurs par question et les absences. Le second script
contrôle les deux chemins manuellement ancrés et les 135 jointures.
Les coûts de sortie et totaux de CVA6 restent non mesurés.

## Mesures API du pilote précédent

Exécuter `python -m scripts.rq3_token_table public-rq3-7q-49947386628.zip`
sur [l'archive 7Q](https://github.com/Antoine310/scientist_parseur/actions/runs/49947386628/artifacts/17068512179).
Le CSV par modèle et phase inclut les répétitions séparément.
[Mesures individuelles permanentes](https://github.com/Antoine310/scientist_parseur/pull/435#issuecomment-7791331817).
Les tokens de raisonnement sont déjà compris dans la sortie.

| Bras 7Q | Réponses | Entrée | Sortie | Total |
|---|---:|---:|---:|---:|
| A brut | 32 | 20 512 | 2 963 | 23 475 |
| B RTLPrep | 32 | 27 200 | 3 029 | 30 229 |
| C combinaison | 32 | 31 552 | 2 804 | 34 356 |
| Principal | 96 | 79 264 | 8 796 | 88 060 |
| Répétitions | 12 | 9 920 | 902 | 10 822 |
| Ensemble | 108 | 89 184 | 9 698 | 98 882 |

Sur le petit circuit public, surcoût total B de 28,8 % et C de 46,4 %
par rapport au brut. Les résultats matériels étaient exacts dans les
trois bras, les écarts de citation restent documentés en #435.
