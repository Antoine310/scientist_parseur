# PR176 — Catalogue vérifiable des contrats hors sélection

Le catalogue conserve les reçus de la #156 et réunit les rapports #157 à #175 par pointeur AST et empreinte de reçu. Le runner vérifie les empreintes des trois entrées communes et celles de chaque détail. Une occurrence indique au plus une admission et peut porter plusieurs refus historiques, même si un contrat ultérieur l'a admise. Le catalogue garde les refus au niveau du contrat et les cas encore ouverts au niveau du site. Les doubles admissions, les reçus incohérents et les identités d'entrée différentes sont rejetés.

| Corpus | Population | Admissions locales | Résidu | Résidu avec refus | Événements de refus |
|---|---:|---:|---:|---:|---:|
| Cœur | 2 594 | 2 432 | 162 | 74 | 927 |
| ALU | 133 | 118 | 15 | 3 | 13 |

Les événements de refus incluent ceux des sites admis ensuite et peuvent se répéter par occurrence. Les 88 et 12 sites ouverts qui ne portent aucun refus explicite restent au registre. L'oracle de transposition indépendante compare chaque décision et chaque reçu et fixe les empreintes stables du catalogue. Le résidu reproduit celui de la #175. Le rapport contient les références de provenance et les métriques du catalogue. Les modèles sémantiques natifs restent dans leurs propres rapports. Les chiffres mesurent le sous-inventaire #156 et la portée des contrats locaux.

Les quatre tests ciblés et le rejeu Cloud ont réussi. Ce jalon traite l'identité et la provenance des rapports. La simulation et le formel de chaque modèle restent dans son contrat, avec les preuves validées par leurs fixtures. L'exécution et le contre-audit CI de ce nouveau catalogue restent à constater.

## Actualisation #180

La #180 produit le même schéma à partir des rapports #157–175 et du [contrat #179](composed-enum-guards-pr179.md), avec une liste explicite de producteurs. Les dossiers #176 à #178 sont des consommateurs de preuves et ne font pas partie des admissions. Le nouveau catalogue de la #180 contient 2 434 admissions sur 2 594 et 160 sites résiduels sur le cœur, ainsi que 118 admissions sur 133 et 15 sites résiduels sur l'ALU. Le nombre d'événements de refus reste de 927 et 13.

L'oracle de transposition préalable donne l'empreinte `5192160d9546b4bb584b29d77a00aebcec3b026b179628d5c82c1dd29c1e4025` pour le cœur. Le chargement avec la vue #177 retrouve les deux sites #179 aux lignes 627 et 1004 du contrôleur. Le rapprochement avec #178 confirme les admissions locales pour les 70 sites directs observés de `ctrl_fsm_ns` et le site de `csr_op_o`. Les preuves de faisabilité, de priorités et de transitions restent à établir.
