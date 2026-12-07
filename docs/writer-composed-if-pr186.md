# PR186 — Priorité locale des branches sous DBG_FLUSH

Le contrat reprend les 96 paires ouvertes de #185. Il qualifie les chemins 285–1247 et 285–1251. La première lecture est `data_err_i` à la ligne 1230. Le chemin continue dans son bras else, puis évalue à la ligne 1241 un arbre booléen de six scalaires résolus. Les deux sites de lecture et les pointeurs des affectations restent explicites dans le rapport.

L'oracle source reconstruit indépendamment la famille fausse du prédicat composé. Avec l'erreur de données à zéro, 61 valuations mènent au bras de 1247 et trois au bras de 1251. Les 256 verdicts de comparaison correspondent à deux paires sur 128 valuations locales chacune. L'empreinte est `4d8b454422fa7eff5a9f335d3dd2253048286f5f4e2f73683ab5c055526c7c40`. Les 94 paires restantes sont ouvertes. Ces valuations portent sur les points de contrôle, avec leurs dépendances de mise à jour et l'atteignabilité dans le CPU encore à établir.

Le banc du véritable contrôleur force la sélection DBG_FLUSH et trois signaux internes pour exposer chacune des 128 combinaisons abstraites. Il vérifie 1 024 lectures de contrôle, 128 acquittements d'erreur et 128 prochaines valeurs avec Verilator 5.040. Les états observés sous forçage ne mesurent pas la couverture dynamique du cœur. Le RTL épinglé reste inchangé.

Yosys SAT vérifie sur une fixture binaire la couverture et l'exclusion mutuelle des deux chemins lorsque la première garde laisse passer. Il détecte le mutant qui ignore la priorité de l'erreur de données, avec `select_i=1`. Les 32 tests ciblés et les 3 738 tests de la suite Cloud ont réussi, avec dix ignorés. Les scénarios hérités du banc ont été rejoués. CI et contre-audit restent à constater.
