# Catalogue MCP des résultats scientifiques

`rtl_evidence_catalog` expose des résultats locaux avec une révision RTL, un
composant, un type, un verdict, une portée, des hypothèses et des limites. Le
catalogue est fourni explicitement au démarrage et reste indépendant de
l'index et du graphe historique, y compris quand il contient plusieurs designs.
Un filtre sans résultats indique seulement que le catalogue ne contient aucun
reçu correspondant.

```sh
python -m rtlprep evidence-catalog evidence/main244.json --design CVA6 --kind formal_proof
python -m rtlprep mcp --evidence-catalog evidence/main244.json
```

Le CLI et MCP offrent les mêmes filtres exacts par design, type et identifiant.
La pagination par `offset` et `limit` est bornée à 50 entrées et 128 Kio de
JSON compact. `next_offset` permet de reprendre. Le serveur lit le catalogue
au démarrage et fournit son SHA-256. Les données de provenance identifient le
dépôt et le commit de la CI, le run, l'archive et son SHA-256, puis le membre
JSON, son SHA-256 et son pointeur JSON. Le serveur valide le format du
catalogue. La vérification de ses affirmations se fait lors de la production
et de l'audit hors ligne.

| Type | Verdicts | Périmètre |
| --- | --- | --- |
| `formal_proof` | `proved` | Propriété sous les hypothèses du banc formel |
| `formal_cover` | `witnessed` | Atteinte d'un objectif du banc formel par un témoin |
| `simulation_observation` | `observed` | Événements observés sur les trajectoires dirigées |
| `trace_field_comparison` | `matched`, `discrepant`, `unqualified` | Concordance, divergence ou qualification ouverte des champs listés |

## Corpus vérifié

Le catalogue retient dix résultats du run post-fusion
[48037252921](https://github.com/Antoine310/scientist_parseur/actions/runs/48037252921)
sur `9a67b7fb15938e166bfd4dec3f7850fe34236bf7`. Les
[certifications du lot 9](https://github.com/Antoine310/scientist_parseur/pull/244#issuecomment-7515792085)
restent la référence pour les périmètres et dettes de la pile intégrée.

- CV32E40P. Induction sur l'assemblage du LSU et observation de `minstret`
  sur huit trajectoires. Les quatre incréments et les quatre contrôles inhibés
  précèdent la réponse finale. Le retrait architectural reste ouvert.
- RVFI. Six reçus distincts pour les couples PC/mot, l'ordre et l'indication de
  trap, les adresses, les résultats des registres des loads, les masques,
  et les champs non qualifiés. Les 36 masques sont inversés par rapport aux
  opérations OBI et ISA. PC suivant, `rvfi_stop_cycle` et données mémoire
  sont restés à zéro. Les lignes brutes, valeurs attendues et logs sont
  conservés dans le membre référencé de l'archive de [#244](official-rvfi-observations-pr244.md).
- CVA6. Même contrat de consultation pour la preuve inductive et les trois
  témoins de contrôle du RAS RV32 à deux entrées. Le rejeu SBY/Z3 sur les cinq
  blobs officiels épinglés reproduit le résumé des cinq tâches, y compris le
  contre-exemple du mutant de priorité. La preuve porte sur le modèle formel
  du RAS. La généralisation à d'autres blocs et configurations reste à
  évaluer sur un lot réservé.

## Reproduction du catalogue

Télécharger les archives originales en ZIP. Les identifiants sont
`16158971016` (member), `16156534078` (formal) et `16158526294` (CVA6).
Le producteur contrôle leurs SHA-256 et CRC. Il recalcule les observations
du compteur et les rapprochements RVFI à partir des traces et oracles.
Les résultats formels s'appuient sur les reçus de SBY et les vérifications
spécifiques à chaque banc.

```sh
python -m scripts.build_evidence_catalog_pr245 \
  --member member.zip --formal formal.zip --cva6 cva6.zip --out /tmp/rtl-evidence.json
cmp /tmp/rtl-evidence.json evidence/main244.json
```

Les archives originales ont des durées de rétention propres à GitHub Actions.
Le catalogue contient leurs empreintes et les références des fichiers pour
permettre le contrôle à partir de copies conservées.

## Vérification hors ligne des citations

`verify-evidence` prend un catalogue et les ZIP originaux explicitement
associés à leurs identifiants. Il recalcule les empreintes des archives et
des rapports, contrôle le CRC des membres consultés et résout les pointeurs
JSON. Le résultat `locator_verified` qualifie la référence dans les
octets fournis. Le contrôle scientifique du lien entre un résultat et son
oracle reste à la charge de l'audit propre au corpus.

```sh
python -m rtlprep verify-evidence evidence/main244.json \
  --archive 16158971016=member.zip --archive 16156534078=formal.zip \
  --archive 16158526294=cva6.zip
python -m rtlprep verify-evidence evidence/cva6-decoder-heldout.json \
  --archive 16156594245=decoder.zip
```

Le [contrat AXI-Stream](axis-register-queue-proof.md) fournit deux reçus
supplémentaires dans `evidence/axis-register-pr247.json`. Ils identifient
la preuve PDR et les trois témoins du registre skid dans le
[run 48056500037](https://github.com/Antoine310/scientist_parseur/actions/runs/48056500037).
Le job formel est réussi et le résumé CI est identique au rejeu Cloud.
Les VCD sont validés lors de la production du catalogue par un rejeu Python
des transactions de ports.

```sh
python -m rtlprep verify-evidence evidence/axis-register-pr247.json \
  --archive 16165579568=axis-formal.zip
python -m rtlprep mcp --evidence-catalog evidence/axis-register-pr247.json
```
