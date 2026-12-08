# Pilote d'évaluation des agents sur RTL épinglé

Le catalogue a été mis au point sur CV32E40P et le RAS de CVA6. Pour tester
son transfert, ce pilote réserve un autre bloc de CVA6, le décodeur
d'instructions compressées, au commit
`742dc82a0c706e0a3bfb98b709fd3ee06d50d12a`, configuration
`cv32a6_imac_sv32`. Ce bloc est distinct des blocs de mise au point. Le
catalogue de transfert est conservé dans un fichier séparé. Les analyses de
CVA6 antérieures au pilote restent publiques.

## Oracle et résultats du corpus

L'archive officielle de la [CI post-fusion](https://github.com/Antoine310/scientist_parseur/actions/runs/48037252921)
contient les résultats de la #44, identifiant `16156594245`. Le producteur
`scripts.build_heldout_evidence_pr246` vérifie le ZIP, les cinq blobs
officiels, les quatre tests du xUnit et les contre-exemples des quatre mutants
par l'oracle ISA indépendant. Le rejeu Verilator 5.040 et cocotb a produit
un résumé gold identique octet pour octet. Les 9 216 vecteurs terminés se
répartissent sur C.ADDI/C.NOP, C.ADDI4SPN, C.LW et C.SW. Le cas réservé
C.ADDI4SPN qualifie les drapeaux et laisse le mot résultant hors contrat.
Le résultat est une observation locale en simulation à deux états.

```sh
python -m scripts.build_heldout_evidence_pr246 \
  --archive pr44.zip --source-root upstream_cva6 --out /tmp/decoder.json
cmp /tmp/decoder.json evidence/cva6-decoder-heldout.json
```

## Comparaison appariée

| Condition | Données fournies |
| --- | --- |
| `raw` | RTL épinglé du bloc avec numéros de ligne |
| `indexed` | Même RTL et projection des ports de l'index élaboré par slang 12.1 |
| `mcp` | Même paquet indexé et résultat sourcé du vrai serveur MCP |

Les sept questions, leur ordre et les plafonds de tokens sont identiques dans
le triplet. Le code mélange l'ordre des questions par graine et garde le
corrigé hors des trois paquets. Le pilote compare le **contenu fourni**. Une
campagne distincte pourra mesurer la recherche interactive par agent.

Préparer avec le SDK MCP installé dans l'environnement verrouillé.

```sh
python -m scripts.run_agent_pilot_pr246 prepare \
  --source-root upstream_cva6 --out /tmp/rtl-agent-pilot --seed 246
```

Pour une répétition, remettre chaque paquet à une session fraîche de la même
révision de modèle, avec les mêmes paramètres et aucun autre contexte.
Alterner l'ordre des conditions entre répétitions. Utiliser les comptes
effectifs du fournisseur ou du tokenizer du modèle, en incluant les messages
de cadrage. Conserver les sorties brutes. Le dossier de soumissions contient
`raw.json`, `indexed.json` et `mcp.json`. Chaque fichier donne les champs
`model`, `parameters_sha256`, `packet_sha256`, `input_tokens`,
`output_tokens` et un dictionnaire `answers` avec une entrée par question.
Chaque réponse comporte une valeur JSON `answer` et une liste `citations`.

```sh
python -m scripts.run_agent_pilot_pr246 score \
  --packets /tmp/rtl-agent-pilot --submissions /tmp/model-submissions
```

Le score sépare l'exactitude, les citations qui appuient la réponse dans la
condition, l'abstention et l'affirmation causale injustifiée sur le cas de
retrait architectural. Les plafonds et la révision du modèle sont validés à
partir des métadonnées soumises. Cela suppose un enregistrement fidèle des
tokens et de la configuration par le runner. Les citations RTL sont notées sur
des intervalles de lignes préenregistrés. L'abstention attendue correspond au
cycle de retrait, inconnu dans les données fournies.

## Validation du pilote

Le Cloud a produit les trois paquets à partir du RTL officiel, de l'index
élaboré et d'un appel MCP stdio réel. Le score a été exercé avec des
soumissions synthétiques et des contrôles d'erreur. La campagne de modèle
reste à exécuter. Les sept questions et le corrigé publics servent à
calibrer le protocole. Pour mesurer un effet généralisable, il faudra
réserver un lot de questions annotées indépendamment et gardées hors des
sessions, augmenter le nombre de blocs et de répétitions, puis rapporter
les écarts appariés avec leur incertitude.
