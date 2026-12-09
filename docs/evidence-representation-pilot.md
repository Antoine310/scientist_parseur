# Pilote I1 sur la représentation des connaissances matérielles

## Contrat préalable

La section 0.1 de la [feuille de route v1.1](roadmap-pilotage-2026-12-08.md#01-finalité-scientifique--clarification-du-9-décembre-2026)
place la représentation fournie aux LLM au centre de l'hypothèse
doctorale. Ce pilote avance I1 et C1, avec `PR16-BENCH-01`,
`FUT-AGENT-01` et `FUT-EVIDENCE-BRIDGE-01`. Il vérifie d'abord
le contrôle expérimental de deux variables, la factorisation de la
structure et sa sérialisation, avant de mesurer les réponses d'un
modèle sur des tâches fixées à l'avance.

La base est la #268 certifiée sur
`c5930ffab9cb1c37fc5462d0e9da5259b568c743`, CI 48202364847.
Le corpus de développement est gelé avant implémentation.

| Cas | Catalogue et empreinte SHA-256 | Population attendue |
| --- | --- | --- |
| Mémoire multi-cœurs | `evidence/shared-cpu-memory-pr268.json`, `80c7d70f2465e4a22d5c1b19956e2be41bc4c9ae0205970f90c01766007f9df9` | 10 comparaisons de trace, 2 CV32E40P, 4 CVA6 et 4 Ibex |
| IP, reçu unique | `evidence/external-rtl-pr253.json`, `5d260d83c682a9412a34a1c708c495532404c4a25a3a9c96af73db8787a25875` | `priority-encoder.extremal-selection`, preuve locale |

**Hypothèse.** La factorisation des sujets, sources et énoncés
répétés peut réduire le contexte sur le catalogue multi-cœurs.
Sur une seule fiche, le coût des références peut dominer. Une vue
textuelle peut faire varier la taille à structure identique.

| Condition | Variables expérimentales |
| --- | --- |
| JSON plat | Référence compacte, avec tous les champs originaux |
| JSON factorisé | Même corpus et même ordre des faits, champs répétés factorisés |
| Texte factorisé | Mêmes tables et références que le JSON factorisé, présentation par rubriques |

Le contre-oracle reconstruit chaque vue et compare tous les champs,
dans l'ordre des items, au catalogue sélectionné. Il vérifie aussi
que les deux sérialisations factorisées portent exactement les
mêmes tables. Une référence non résolue, une attribution de source
permutée ou une hypothèse altérée doit faire échouer le contrôle.
Chaque contexte reçoit une empreinte et une taille en octets UTF-8.
Conserver tous les écarts de taille, y compris les surcoûts.

Les simulations, preuves et vérifications des ZIP de la référence
sont acquises. Le coût local attendu est une lecture de deux petits
catalogues, avec exécution du contrôle dans le job de consultation
existant. Les 50 jobs restent en place. Aucun appel de modèle,
score d'exactitude, coût tokenisé ou résultat du corpus final
n'entre dans ce contrat. Ce jalon laisse ouvertes les comparaisons
avec le RTL brut, la recherche textuelle et l'accès MCP.
