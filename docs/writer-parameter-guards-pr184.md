# PR184 — Exclusion locale par gardes de paramètres d'instance

Le contrat examine les 187 paires ouvertes de la #183. Une paire reçoit un verdict d'exclusion locale si un de ses sites demande un bras contradictoire avec la valeur binaire d'une garde de paramètre dans cette élaboration. Le producteur vérifie la déclaration de paramètre, la transmission au parent immédiat et l'initialiseur binaire terminal. Les comparaisons exigent une conversion préservant la valeur de l'opérande et une constante littérale binaire. Les indications de repli du compilateur corroborent cette reconstruction.

Sur le contrôleur épinglé, `COREV_PULP` à la ligne 717 bloque 19 sites. `COREV_CLUSTER == 1'b1` aux lignes 952 et 992 en bloque trois. Chaque référence aboutit à l'initialiseur du cœur en passant par `id_stage_i`. Les valeurs sont 0 dans cette élaboration exacte. Les pointeurs des déclarations et des initialisations restent accessibles dans le rapport.

Le contre-rejeu indépendant retrouve 86 paires localement exclues et 101 paires ouvertes. Il vérifie 150 reçus répartis sur les deux membres des paires et 22 sites distincts. L'empreinte est `7e47286b6a146df5ef548d4c6e0299bb3a03f7c3b1d1487a87d7a8ddfbfcf55b`. Une preuve d'incompatibilité d'un bras vaut pour cette configuration. Le recensement des écritures possibles d'un cœur complet, les valeurs dynamiques hors des observations et les priorités générales restent des questions ouvertes. Les refus des précédents jalons sont conservés.

Le banc du véritable contrôleur observe trois états forcés dans chacune des quatre combinaisons de `COREV_CLUSTER` et `COREV_PULP`. Les douze comparaisons confirment sous ces stimuli l'effet distinct de chaque paramètre sur la prochaine valeur. Les autres écritures gouvernées par ces paramètres sont reliées au prédicat par l'AST. Le RTL épinglé reste intact. Le catalogue des RHS et le graphe historique conservent leurs dénominateurs. Ce jalon n'ajoute pas de verdict solveur.

Validation Cloud avec Verilator 5.055, 26 tests ciblés et suite complète de 3 732 réussites et 10 ignorés. Rejeu des deux scénarios précédents sur le banc étendu réussi. CI avec Verilator 5.040 et contre-audit à constater.
