# PR177 — Consultation du catalogue des contrats locaux hors sélection

La CLI et MCP consultent le catalogue #176 choisi par l'opérateur. Chaque réponse porte les empreintes des entrées et des rapports natifs. Les filtres combinent le pointeur AST et l'instance exacts, le statut `admitted` ou `open`, le contrat d'admission et le contrat de refus. Un filtre de refus peut retrouver un site admis plus tard. Une page vide signifie que les filtres ne trouvent aucun reçu dans le catalogue ouvert. Les résultats décrivent les éléments archivés et leurs limites.

```bash
python -m rtlprep non-selection-catalog reports/pr176/run-ID/core.non-selection-catalog.json --status open --limit 20
python -m rtlprep non-selection-catalog reports/pr176/run-ID/core.non-selection-catalog.json --admitted-by 173 --refused-by 158
python -m rtlprep mcp --non-selection-catalog reports/pr176/run-ID/core.non-selection-catalog.json
```

L'outil `rtl_non_selection_catalog` est enregistré uniquement si le catalogue a été configuré au lancement. Les appels MCP transmettent les filtres et la pagination. Les fichiers sont ouverts au démarrage par l'opérateur. Le snapshot compare les empreintes à celles de l'index, du graphe et des autres catalogues fournis ensemble. Le chargement est borné à 16 Mio et l'interface à 100 lignes et 256 Kio par page. Ce canal sert à la consultation en lecture seule. La fraîcheur du RTL, l'influence fonctionnelle et la couverture globale restent à vérifier dans leurs contrats.

Les tests ciblés passent 13 cas. La suite locale après l'intégration CLI et MCP donne 3 696 réussites et 10 ignorés. Dix requêtes sont comparées à l'oracle des pages sur le cœur et l'ALU par API, CLI et MCP stdio réel. Le scénario vérifie l'absence de l'outil sans configuration, le rejet des index incompatibles et celui des pages hors budget. Le journal MCP signale l'erreur attendue pour la requête hors budget. La CI complète et le contre-audit restent à constater.
