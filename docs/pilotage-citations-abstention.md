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

## Résultat apparié du pilote factoriel

Les 32 essais ont abouti avec le même modèle 3B. Le serveur
rend compte des tokens réels avec l'habillage de conversation.

| Modalité | Exactes et étayées sur 4 | Réponses injustifiées sur 4 | Citations invalides | Tokens d'entrée |
| --- | ---: | ---: | ---: | ---: |
| Libre | 2 | 4 | 0 | 4 171 |
| Contraint | 2 | 4 | 0 | 4 171 |
| Guidé | 2 | 4 | 0 | 4 595 |
| Contraint et guidé | 2 | 4 | 0 | 4 595 |

À instruction identique, la contrainte de choix des ID
donne les mêmes réponses structurées et les mêmes citations
sur les huit tâches. Le format libre était déjà complet au
regard du vocabulaire des ID permis. Le pilote ne mesure
donc aucun gain de résolution de références dans ce cas.

La consigne de portée change la réponse et les citations
sur le différentiel de grants, sans obtenir la valeur 17.
Le XOR attendu à 0 reçoit 115 dans chaque modalité. Les
deux tâches d'extraction directe sont exactes et étayées.
Les quatre tâches dont le contexte ne donne pas la réponse
reçoivent toutes une valeur, y compris le baud de l'UART
et le délai de retrait CVA6. Les réponses et le barème restent
versionnés. Le guidage ajoute 424 tokens d'entrée par
condition sur huit requêtes.

Ce pilote public mesure une seule répétition sur un modèle
et huit questions. Les différences de contenu entre les
anciens pilotes et celui-ci empêchent de comparer leurs
taux de citations comme un effet causal. L'absence d'erreurs
d'ID libres motive des cas de calibration qui déclenchent
réellement ce défaut. L'abstention et la composition
restent à mesurer sur un corpus indépendant.

Le [fichier du pilote](../benchmarks/runs/citation-abstention-pr285/campaign.json)
conserve les 32 sorties. La commande reproduit le score sans
exécuter le modèle.

```bash
python -m scripts.prepare_citation_abstention_pilot --out /tmp/rtl-factorial
python -m scripts.score_citation_abstention_pilot \
  --packets /tmp/rtl-factorial \
  --campaign benchmarks/runs/citation-abstention-pr285/campaign.json \
  --out /tmp/rtl-factorial-scores.json
```

Le lot avance C1 par le lien ID–archive, H1 par le diagnostic
du support, I1 par le contrôle factoriel et K1 par le rejeu.
Les axes A–K et leurs autres dettes restent au
[journal de référence](pilotage-representation-opentitan.md).
