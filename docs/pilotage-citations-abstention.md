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

## Diagnostic des 45 sorties

| Lot | Citations présentes | Citations non résolues | Réponses exactes sur tâche étayable sans support complet | Affirmations sans information |
| --- | ---: | ---: | ---: | ---: |
| #279 | 14 | 11 | 7 | 9 |
| #282 | 7 | 11 | 12 | 6 |

Les références non résolues de la #279 sont onze ID absents.
Dans la #282, quatre ID présents ont été décorés, six
localisateurs sont mal formés et une ligne manque. Les sept
citations présentes de la #282 ne suffisent à aucune réponse
exacte avec support complet. Le diagnostic préserve donc une
distinction entre pouvoir sélectionner une référence valide
et pouvoir citer tous les faits pertinents.

## Plan factoriel gelé

Huit tâches de développement sont fixées avant exécution,
quatre étayables et quatre sans réponse dans les fiches
livrées. Les questions proviennent de trois catalogues
certifiés où figurent OpenTitan, CV32E40P, CVA6, Ibex,
un encodeur de priorité et un UART. Chaque contexte inclut
deux ou trois fiches, dans le même ordre entre modalités.
Les champs de scope, hypothèses, limites, verdict, identifiant
et métriques sont préservés. Un reçu externe au prompt relie
chaque ID aux références de provenance du catalogue épinglé.

| Modalité | Schéma de citation | Instruction |
| --- | --- | --- |
| Libre | Chaînes libres | Abstention générale |
| Contraint | Enum de tous les ID présents dans le paquet | Abstention générale |
| Guidé | Chaînes libres | Vérifier la portée et l'information nécessaire |
| Contraint et guidé | Même enum complète | Même vérification de portée |

Les permutations de modalités sont fixées par la graine 285.
L'enum donne tous les ID, y compris les distracteurs.
La liste de citations peut rester vide dans chaque condition.
Les réponses attendues et les supports obligatoires restent
hors du paquet. Le contrôle principal sépare l'exactitude et
le support complet sur les quatre tâches étayables des réponses
injustifiées sur les quatre autres. Sont aussi conservés les
citations invalides, abstentions, interruptions, tokens et temps.
Le modèle 3B, son poids, sa calibration et son template restent
celui de la #279. Un seul essai par couple question-modalité,
température nulle, 6 000 tokens d'entrée et 128 en sortie.
