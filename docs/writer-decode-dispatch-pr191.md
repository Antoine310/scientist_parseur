# PR191 — Conditions nécessaires des deux dispatchs de DECODE

Le contrat reprend les 78 paires ouvertes du catalogue #190. Parmi elles, 60 concernent deux instructions adjacentes d'un même bloc combinatoire. Les modèles des cases 541 et 677 dérivent des expressions élaborées, avec les pointeurs des étiquettes et des branches par défaut. Le modèle prend aussi en compte le chemin 535, qui court-circuite le premier case quand `illegal_insn_i` est vrai.

Les cinq lectures rapprochées correspondent aux ports d'entrée `illegal_insn_i`, `ebrk_insn_i`, `ecall_insn_i`, `mret_insn_i` et `uret_insn_i`. Le producteur vérifie leurs déclarations et les cibles explicites dans la liste d'instructions commune. La stabilité des valeurs à leurs points de lecture est une hypothèse du modèle. Chaque case évalué admet au plus une étiquette vraie. Le domaine binaire inclut le masque nul et exclut X/Z ainsi que les masques multi-étiquettes.

L'énumération indépendante des 13 entrées projette 429 des 8 192 valuations binaires sur 20 couples de bras. Parmi les 60 paires du bloc commun, 34 sont incompatibles sous ces hypothèses et 26 restent ouvertes. Les 18 paires hors contrat sont conservées. Les résultats ne changent pas les 78 statuts ouverts du catalogue #190. Les autres gardes, la co-exécution effective, les priorités et les valeurs au cycle restent à établir.

La fixture de dispatch vérifie toutes les valuations avec Verilator 5.040 et les 50 cases du tableau des bras concordent. La preuve Yosys SAT vérifie la projection binaire et détecte un mutant du chemin ecall. Les sources épinglées servent à l'élaboration et au rapprochement de la population. La nouvelle simulation porte sur la fixture.

Les huit tests ciblés et la suite Cloud de 3 759 réussites et dix ignorés passent. Le premier essai de banc a signalé un index de tableau trop large. Le banc corrige la largeur après vérification de la borne. La CI et le contre-audit restent à constater.
