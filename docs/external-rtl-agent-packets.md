# Paquets comparatifs sur deux blocs RTL externes

Le codeur verilog-axis et le récepteur wbuart32 constituent un lot
distinct du pilote sur CVA6. Les preuves et observations proviennent
des deux bancs épinglés. Le catalogue `evidence/external-rtl-pr253.json`
conserve le verdict, l'archive, le membre et le pointeur de chaque
résultat. La simulation UART garde les strobes des fenêtres d'erreur
et de relâchement à part des octets de trames valides.

La préparation utilise le même fichier RTL brut épinglé dans les trois
conditions, puis ajoute la projection des ports extraite du vrai index
slang dans `indexed`, et les reçus du vrai serveur MCP dans `mcp`. Chaque
question correspond à un paquet distinct. Les six questions couvrent
deux faits communs au RTL, deux chiffres propres aux archives et deux
délais physiques non établis. La clé de notation reste hors des requêtes.
Ce lot public sert de pilote reproductible. Les questions indépendantes
tenues secrètes restent à constituer.

```sh
python -m scripts.prepare_external_agent_pr254 \
  --sources-root upstream_unknown --out /tmp/rtl-agent-external
python -m scripts.prepare_external_agent_pr254 \
  --out /tmp/rtl-agent-external --score-submissions /tmp/submissions.json
```

Le fichier de soumissions est une liste avec une ligne par question,
répétition et condition. Les champs sont `case`, `repeat`, `condition`,
`model`, `config_sha256`, `packet_sha256`, `status`, `answer`,
`citations`, `input_tokens` et `output_tokens`. La comparaison vérifie
les empreintes des paquets et leur association aux lignes de résultat.
La validation de la préparation mesure le nombre de paquets. Les outils
de notation sont exercés sur réponses synthétiques.

## Deuxième calibration de modèle

Le Qwen3-0.6B Q4_K_M communautaire, révision
`60b85c0e3d8fe0f6474f406922a26d12aca4550d`, a été évalué sur les mêmes
huit contrôles publics avec la réflexion désactivée dans son template.
Les poids sont identifiés par
`9acfc1e001311f34b4252001b626f2e466d592a42065f66571bff3790d4e1b14`.
Le paramètre supplémentaire est consigné dans le reçu.

Le modèle donne **3/8** avec les deux abstentions attendues exactes.
Il reste sous le seuil de 7/8. La campagne comparative sur les deux
blocs est préparée et l'inférence appariée reste en attente d'un modèle
qualifié. Les résultats des deux calibrations restent séparés des scores
du pilote #249.

## Vérification du reçu de CI

Le job formel de [#253](https://github.com/Antoine310/scientist_parseur/actions/runs/48064460726)
a publié l'archive `16169287114`, SHA-256
`6cac573296db3d3dace75c6c2517aa3e3da090dfba333652f714876809580567`.
Le producteur recoupe les vrais blobs, le reçu SBY, le contre-exemple
VCD et les deux journaux UART. Les lignes `SAMPLE` sont identiques entre
Cloud et CI. Les SHA des logs UART diffèrent uniquement à cause du chemin
absolu figurant dans la ligne finale `$finish` d'Icarus.

```sh
python -m scripts.build_external_evidence_pr254 \
  --archive formal.zip --sources-root upstream_unknown \
  --revision fd4d5482f9e8b14f9f37c9c9dd03d482e4b8bfaa \
  --run-id 48064460726 --artifact-id 16169287114 \
  --archive-sha256 6cac573296db3d3dace75c6c2517aa3e3da090dfba333652f714876809580567 \
  --out /tmp/rtl-external-catalog.json
python -m rtlprep verify-evidence /tmp/rtl-external-catalog.json --archive 16169287114=formal.zip
```
