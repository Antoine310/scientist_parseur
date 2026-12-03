# PR155 — Consultation CLI et MCP du catalogue hors capture

La [PR154](https://github.com/Antoine310/scientist_parseur/pull/154) produit un catalogue JSON des 18 occurrences. La PR155 ajoute une consultation en lecture seule par instance exacte, pointeur AST et statut d'évidence. Les réponses incluent les empreintes des trois entrées communes et conservent les refus individuels. La ligne native est disponible sur demande. Une recherche sans résultat signifie que le catalogue ne contient aucune ligne correspondante.

```bash
python -m rtlprep omission-knowledge catalog.json --status prior_positional_evidence --include-native --limit 5
python -m rtlprep mcp --omission-knowledge catalog.json
```

Le serveur enregistre `rtl_omission_knowledge` seulement quand l'opérateur configure le catalogue au démarrage. L'appel accepte des filtres et une pagination, sans chemin de fichier. Si l'opérateur configure aussi l'index, le graphe ou un autre catalogue d'analyse, les empreintes doivent correspondre. Le lecteur reconstruit les liens et digests à partir des rapports embarqués. La vérification contrôle la cohérence interne. La fraîcheur du RTL, la sémantique complète et la composition des contextes restent hors de ce contrat.

La suite Cloud a réussi 16 tests ciblés, 3 493 tests au total et sept requêtes identiques via l'API, la CLI et le vrai protocole MCP stdio. Le rejeu vérifie l'absence de l'outil par défaut, la projection des enregistrements natifs et les lectures sans résultat. La première tentative stdio a échoué sur un nom d'attribut du SDK. La vérification corrigée utilise l'attribut Python `input_schema`. Le verdict CI et l'audit du head restent à constater.
