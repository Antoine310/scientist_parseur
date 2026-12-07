# PR192 — Composition des gardes du bloc commun de DECODE

Les 60 paires du bloc commun de #191 sont rapprochées des 13 conditions `if` élaborées et des deux dispatchs. Le modèle lie les lectures à leur déclaration et associe chaque valeur requise au pointeur de son expression. Les 24 axes sont binaires et chaque signal a une valeur fixée aux lectures représentées. Les cases évalués supposent au plus une étiquette vraie. Le registre conserve ces hypothèses comme prémisses.

L'oracle préparé à partir du RTL épinglé retrouve 42 incompatibilités sous prémisses, dont huit ajoutées aux 34 de la projection #191. Il vérifie les valeurs des témoins pour les 18 autres paires du bloc, sur 846 couples paire-valuation dans le modèle. Le décompte est distinct des 18 paires hors contrat qui commencent à la ligne 285. L'empreinte est `72bbe0c4280dc48225a0055a73f8ed88c3a75eed11110556e44cf514fc018e0a`. Le catalogue #190 conserve les 78 obligations.

Douze scénarios du vrai contrôleur sous Verilator 5.040 concordent sur 96 lectures stimuli, 12 acquittements et 12 prochaines valeurs. Le banc observe notamment le passage de FLUSH_EX à DBG_FLUSH sous les stimuli fence.i avec pas à pas. Les observations portent sur la sortie du calcul combinatoire avec l'état DECODE forcé. La fixture Yosys SAT vérifie quatre contradictions de gardes couvrant les huit exclusions supplémentaires et détecte un mutant qui retire la condition de disponibilité. Les témoins restent des valeurs du modèle. La stabilité effective au cours d'une invocation réelle, la couverture dynamique du cœur et la priorité générale restent des dettes.

Onze tests ciblés et une suite Cloud de 3 762 réussites et dix ignorés passent. Le banc épinglé est rejoué pour les scénarios hérités. CI et contre-audit à constater.
