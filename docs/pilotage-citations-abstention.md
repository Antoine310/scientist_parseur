# Lot I1 sur les citations et l'abstention

Le lot OpenTitan #280–282 est clos côté brouillons. La
[#282 certifiée](https://github.com/Antoine310/scientist_parseur/pull/282#issuecomment-7563790554)
fixe les 21 essais de comparaison au RTL au head
`71c6dfe24415487ae6847f1c75112fcfae8a18b6`, CI `48339141443`.
Le lot suivant applique la [feuille de route v1.1](roadmap-pilotage-2026-12-08.md).
Il traite I1/H1/C1/K1 et les dettes `FUT-AGENT-01`,
`PR16-BENCH-01` et `FUT-EVIDENCE-BRIDGE-01`.

| Contrat | Hypothèse et vérification |
| --- | --- |
| Diagnostic des sorties | Reclassifier les 45 réponses déjà publiques. Distinguer une référence présente, une décoration d'ID, un ID absent et un support incomplet. Les scores et cas inconnus antérieurs conservent leur barème. |
| Paquets factoriels | Geler des questions nouvelles de développement et leur oracle. Maintenir les mêmes faits et questions entre modalités. Séparer la contrainte de choix des identifiants de la consigne d'abstention. |
| Rejeu calibré | Reprendre le modèle 3B et la recette certifiée. Rapporter réponses, citations, abstentions, plafonds et tokens pour les quatre modalités. Conserver les sorties négatives et vérifier les nouveaux artefacts. |

Le diagnostic opère hors ligne sur les sorties, paquets et
barèmes versionnés. Un ID décoré garde son statut de citation
invalide. Une citation présente peut couvrir une partie du
support sans étayer une réponse complète. Le fait de citer une
source n'établit pas à lui seul l'exactitude de la réponse.
Aucun modèle n'est relancé pour ce diagnostic.

Le prochain pilote public ne règle pas les prompts du corpus
final. Les axes A–K, les preuves antérieures et les dettes
hors lot restent référencés dans le journal précédent.
