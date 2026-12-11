# Reçus MCP de mémoire alignée sur trois cœurs

Les deux programmes de la #204 définissent une même séquence de data
sur CV32E40P, CVA6 et Ibex. Un store initialise `0x40` à
`0xfffffff9`. Un load relit ce mot. Le dernier store écrit 17 ou 115
à `0x44` selon le chemin de branchement. Le catalogue porte sur deux
profils directs CV32E40P, quatre profils AXI CVA6 et quatre profils
Ibex. Le délai configuré est renseigné pour les bancs qui imposent
explicitement 1 ou 32 cycles après acceptation de la lecture.

La construction rejoue les oracles des traces, contrôle les images
binaires et les empreintes des journaux, et exige les ZIP archivés
avec leurs métadonnées Actions de confiance. Elle rapproche les
reçus publiés des résultats recalculés. La vérification finale
`verify_catalog` relit les ZIP et résout les dix pointeurs JSON.

Préparer un objet JSON avec les clés `cv32`, `cva6`, `ibex`.
Chaque entrée indique `artifact_id`, `run_id`, `revision` du
code RTLPrep validé, et `archive_sha256` sans préfixe. L'entrée
`cv32` désigne l'archive `member-writes-pr80` d'un run certifié
qui contient #203 et #204. Les autres entrées désignent les
archives `rtlprep-cva6-boot-signature` et
`rtlprep-ibex-boot-signature` portant les profils `latency1` et
`latency32`. Les IDs et empreintes doivent provenir des
métadonnées GitHub vérifiées pour les commits correspondants.

```bash
python -m scripts.build_cpu_memory_catalog \
  --metadata cpu-memory-sources.json \
  --archive "$CV32_ARTIFACT=$CV32_ZIP" \
  --archive "$CVA6_ARTIFACT=$CVA6_ZIP" \
  --archive "$IBEX_ARTIFACT=$IBEX_ZIP" \
  --official-cv32 "$CV32_CHECKOUT" \
  --output cpu-memory-catalog.json
python -m rtlprep mcp --evidence-catalog cpu-memory-catalog.json
```

Le [catalogue candidat](../evidence/shared-cpu-memory-pr268.json)
et sa [description des sources](../evidence/shared-cpu-memory-pr268-sources.json)
sont livrés dans le dépôt. La reproductibilité a été contrôlée sur
les ZIP GitHub 16235956643, 16234967848 et 16236371857.
L'empreinte du catalogue est
`80c7d70f2465e4a22d5c1b19956e2be41bc4c9ae0205970f90c01766007f9df9`.
Les certifications établissent ensuite l'état précis des branches.

La requête `rtl_evidence_catalog` avec `design="Ibex"` et
`kind="trace_field_comparison"` renvoie les quatre reçus Ibex.
Chaque item décrit le profil, son oracle, la portée, les
hypothèses et le pointeur d'archive. Une demande de preuve formelle
ne renvoie aucun item de ce catalogue. Le retrait, les délais
internes, la couverture ISA, l'observation RVFI et les preuves
globales restent ouverts. Le corpus sert au développement et ne
sert pas de corpus réservé à une évaluation finale d'agents.
