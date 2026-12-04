# PR188 — Consultation des preuves locales de paires

Le catalogue #187 est consultable en Python, en CLI et via l'outil MCP stdio `rtl_writer_pair_catalog`. L'opérateur choisit explicitement le fichier de catalogue. Le lecteur vérifie son SHA-256 et charge les références aux preuves dans le `summary.json` produit à côté. Avec un index, un graphe ou un autre rapport autorisé, leurs empreintes doivent correspondre à la même élaboration.

```bash
python -m rtlprep writer-pair-catalog core.writer-pair-catalog.json --status unresolved --limit 5
python -m rtlprep mcp --index rtl_index.json --writer-pair-catalog core.writer-pair-catalog.json
```

La requête filtre par cible exacte, pointeur AST de l'un des sites et disposition. La pagination fournit le total filtré et le prochain offset. Les dispositions permettent de sélectionner les qualifications locales, les exclusions propres à l'élaboration et les obligations ouvertes. Chaque réponse porte les empreintes des rapports référencés et les limites de portée sur la priorité, la temporalité et l'atteignabilité CPU. L'outil MCP est publié uniquement quand le catalogue est configuré.

Huit réponses cœur et ALU ont été vérifiées par balayage indépendant du rapport brut puis comparées aux trois interfaces. Le rejeu contrôle aussi l'absence de l'outil sans catalogue, le refus des indices incompatibles et le rejet d'une page hors budget. Douze tests ciblés et la suite Cloud de 3 750 réussites et 10 ignorés ont réussi. Ce jalon expose des résultats existants. La CI et le contre-audit restent à constater.
