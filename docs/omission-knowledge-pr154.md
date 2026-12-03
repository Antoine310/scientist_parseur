# PR154 — Catalogue versionné des faits hors capture

Le catalogue relie les reçus PR146 aux rapports natifs #147–#153 sur un même AST élaboré. La jointure repose sur le pointeur AST et les empreintes des fichiers. Les 18 occurrences comprennent 13 candidats binaires locaux et cinq occurrences toujours refusées dans le flat, avec des preuves positionnelles historiques liées. Six refus issus du périmètre des producteurs spécialisés sont conservés avec leurs raisons.

Le catalogue JSON version 1 conserve les rapports natifs et les SHA256 canoniques des lignes. Le runner vérifie le SHA256 des mêmes octets qu'il a lus pour chaque rapport, ainsi que les trois entrées communes. Les doubles admissions, les occurrences non reliées, les changements d'identité historique et les promotions sont refusés. Cette première publication est hors ligne. La consultation CLI et MCP bornée reste un jalon distinct.

Validation Cloud, huit tests ciblés et 3 485 dans la suite complète, catalogue de 18 faits produit à partir des rapports locaux du vrai cœur. Aucun nouveau modèle sémantique ou formel. Les campagnes historiques restent dans les mêmes jobs. La CI et l'audit du head restent à constater.
