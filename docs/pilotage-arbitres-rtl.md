# Lot OpenTitan et comparaison avec le RTL

Le lot repart de la [#279 certifiée](https://github.com/Antoine310/scientist_parseur/pull/279#issuecomment-7554461549).
Les trois formats accompagnaient les mêmes faits dans ce pilote.
Les vues factorisées réduisaient les tokens d'entrée et les
réponses exactes avec leurs citations. Les trois questions
d'abstention recevaient une réponse dans chaque condition.
La section 0.1 de la [feuille de route v1.1](roadmap-pilotage-2026-12-08.md)
guide le protocole suivant.

| Contrat | Axe et dette | Critère préenregistré |
| --- | --- | --- |
| Catalogue des arbitres | C1/F1/H1, `FUT-OT-01`, `FUT-EVIDENCE-BRIDGE-01` | Consulter six observations, trois preuves et trois couvertures typées. Vérifier les 12 pointeurs et les hypothèses par profil dans les ZIP certifiés. Le modèle muté reste un contrôle négatif. |
| Corpus OpenTitan et références RTL | I1/G4, `PR16-BENCH-01`, `FUT-AGENT-01` | Préparer des tâches à partir des sources, avec réponses et supports séparés. Comparer les sources épinglées, leur sélection textuelle et les fiches sourcées. |
| Pilote apparié | I1/K1, `FUT-AGENT-01` | Comparer les vues sur le même modèle calibré avec budgets communs et conservation des sorties. Rapporter exactitude, citations, abstention et tokens séparément. |

## Gel des preuves OpenTitan à exposer

- Simulation `#277`, head `14a4fb2dc138bd77323b237bdd970ceb7af0456e`.
  Archive `16290719949`, CI `48315395682`. Le reçu oriente vers
  les six profils et les 663 vecteurs.
- Formel `#278`, head `d3301b2f91b0e3631cf7f55adf53ece136b1de83`.
  Archive `16292382685`, CI `48315681833`. Trois inductions et
  trois témoins pour N=3, 5 et 8. La preuve porte sur les entrées
  binaires et le reset au premier front échantillonné.
- L'oracle de ce transfert croise les reçus, les journaux
  archivés, les empreintes des traces et les blobs officiels.
  Le ZIP est lu hors ligne. Les analyses et preuves déjà
  certifiées sont réutilisées. Les refus doivent laisser le
  catalogue absent. La CI ajoute les contrôles au job MCP
  existant et préserve les 50 jobs.
