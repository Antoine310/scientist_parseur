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
