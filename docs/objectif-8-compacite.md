# Q4 — Coût des réponses de chemins à faits constants

## Protocole avant implémentation

Conserver la vue #443 standard comme témoin. Rejouer chaque port des deux
configurations v3 par instance, en aval, profondeur quatre, conditions
actives, pages de sept, jusqu'à la fin. Inclure les exclusions et les
préfixes isolés. Ne modifier ni les pages ni les dénominateurs. Avant
optimisation, figer le nombre de pages, le coût total et une empreinte
ordonnée des réponses JSON canoniques par configuration.

Compter hors ligne avec le tokenizer historique tiktoken 0.12.0 cl100k_base,
mêmes rangs vérifiés. Comparer les octets et tokens de chaque réponse
JSON canonique complète, légende et métadonnées comprises. Mesurer la
variante compacte forcée, puis une sélection déterministe par taille
en octets ne nécessitant aucun tokenizer dans MCP. Conserver les surcoûts,
égalités et gains. Ventiler par configuration et par présence de plusieurs
ports sur un chemin de la page. Rapporter le coût de chaque page.
Aucune mutualisation de dictionnaire entre appels.

Exiger une reconstruction octet pour octet de la réponse standard depuis
le seul contenu transporté, y compris sources, limites, refus, conditions,
provenance et curseurs. Préserver la réponse par défaut. Vérifier les
références invalides, les homonymes, le budget et les transports CLI/MCP.
La comparaison porte sur le contenu structuré du retour d'outil. Elle
exclut l'enveloppe de transport, les requêtes, les instructions, les
sorties du modèle et la latence. Aucun appel de modèle. Ce corpus public
de développement ne mesure ni qualité de raisonnement ni gain sur RTL brut.

## Témoin gelé sur c572ad0f

Ordre lexicographique des paires (instance, slot numérique), puis offset
croissant. SHA-256 de la concaténation des JSON canoniques avec LF final
par page, LF exclu des mesures unitaires.

| Cœur | Pages | Octets | Tokens | SHA-256 |
|---|---:|---:|---:|---|
| CV32E40P | 950 | 4 727 155 | 1 479 765 | 028299adff0855490ae502ef62de6989e11209ff30a4d7158b3559ebb800f93c |
| CVA6 RV64 | 4 359 | 17 663 628 | 5 429 948 | c2781f4e77571e556d227ad80b7d2090d3c503ab91559d1332b867232b16ef76 |

## Résultats hors ligne

| Population | Pages | Standard | Compact forcé | Automatique | Économie auto |
|---|---:|---:|---:|---:|---:|
| CV32E40P | 950 | 1 479 765 | 1 229 124 | 1 225 050 | 17,21 % |
| Dont plusieurs ports | 635 | 1 303 184 | 1 047 251 | 1 048 469 | 19,55 % |
| Dont départ seul | 315 | 176 581 | 181 873 | 176 581 | 0 % |
| CVA6 RV64 | 4 359 | 5 429 948 | 4 141 590 | 4 125 945 | 24,02 % |
| Dont plusieurs ports | 1 767 | 3 694 163 | 2 490 332 | 2 491 423 | 32,56 % |
| Dont départ seul | 2 592 | 1 735 785 | 1 651 258 | 1 634 522 | 5,83 % |
| Ensemble | 5 309 | 6 909 713 | 5 370 714 | 5 350 995 | 22,56 % |

Totaux pondérés par les tokens du témoin. Une page à plusieurs ports
contient au moins un chemin de longueur supérieure à un. Les deux
sous-populations de chaque cœur sont disjointes. Le compact forcé gagne
sur 3 812 pages, reste à égalité sur six et coûte davantage sur 1 491,
dont 55 pages à plusieurs ports sur CVA6. En mode automatique, 3 126 gains
et 2 183 égalités. La sélection par octets manque certains gains en tokens.
Elle ne garantit pas une économie avec un autre jeu de requêtes ou tokenizer.
Les octets passent de 22 390 783 à 17 623 655 en mode automatique.
Ces résultats ne mesurent pas la difficulté de lecture des références
pour un modèle. Conserver ce risque pour la comparaison expérimentale.

## Format et utilisation

Option presentation de rtl_port_paths en MCP ou de PortPaths.query en
Python. `standard` par défaut, `compact` impose les tables, `auto` change
de format uniquement si la réponse compacte est strictement plus petite
en octets JSON canoniques. Les pages sont formées avant cette décision.
Le mode forcé refuse les réponses dépassant 256 Kio. Les résultats
compacts portent format=port_tables_v1 et une légende autonome.

```sh
python -m rtlprep.signal_context cv32e40p.json "$SHA256" --paths pc_o --kind port --instance cv32e40p_core.if_stage_i.aligner_i --conditions --depth 4 --limit 7 --offset 7 --presentation auto
```

Utiliser les instantanés v3 certifiés de rtlprep-rq-nba-decisions.
Les références de ports et de liens commencent à zéro et restent propres
à chaque page. Les noms complets d'instance sont factorisés. Chaque lien
rassemble le site intermédiaire et son annotation. Les symboles, les
identifiants de sites et les indices de décisions gardent leur portée
d'origine. Aucun résumé par modèle. Pour une réponse de confiance portant
ce format, appliquer rtlprep.compact_paths.expand après décodage JSON.
Le contrôle de canonicité ne fournit aucune authentification.

L'archive rtlprep-rq-compact-paths contient deux rapports avec les mesures
unitaires, le nom des colonnes, les agrégats, les empreintes des témoins
et des rangs et les requêtes de rejeu. Les compteurs de fréquence absents
valent zéro. Le contrôle par page compare les références directement à
la réponse témoin, puis compare les octets après reconstruction complète.
Les requêtes CLI et MCP sont des sondes de transport. Les résultats ne
couvrent pas la facturation API, les éventuels doublons du transport MCP,
le temps de construction ou les tokens de raisonnement.
