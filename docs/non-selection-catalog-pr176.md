# PR176 — Catalogue vérifiable des contrats hors sélection

Le catalogue conserve les reçus de la #156 et réunit les rapports #157 à #175 par pointeur AST et empreinte de reçu. Le runner vérifie les empreintes des trois entrées communes et celles de chaque détail. Une occurrence indique au plus une admission et peut porter plusieurs refus historiques, même si un contrat ultérieur l'a admise. Le catalogue garde les refus au niveau du contrat et les cas encore ouverts au niveau du site. Les doubles admissions, les reçus incohérents et les identités d'entrée différentes sont rejetés.

| Corpus | Population | Admissions locales | Résidu | Résidu avec refus | Événements de refus |
|---|---:|---:|---:|---:|---:|
| Cœur | 2 594 | 2 432 | 162 | 74 | 927 |
| ALU | 133 | 118 | 15 | 3 | 13 |

Les événements de refus incluent ceux des sites admis ensuite et peuvent se répéter par occurrence. Les 88 et 12 sites ouverts qui ne portent aucun refus explicite restent au registre. L'oracle de transposition indépendante compare chaque décision et chaque reçu et fixe les empreintes stables du catalogue. Le résidu reproduit celui de la #175. Le rapport contient les références de provenance et les métriques du catalogue. Les modèles sémantiques natifs restent dans leurs propres rapports. Les chiffres mesurent le sous-inventaire #156 et la portée des contrats locaux.

Les quatre tests ciblés et le rejeu Cloud ont réussi. Ce jalon traite l'identité et la provenance des rapports. La simulation et le formel de chaque modèle restent dans son contrat, avec les preuves validées par leurs fixtures. L'exécution et le contre-audit CI de ce nouveau catalogue restent à constater.
