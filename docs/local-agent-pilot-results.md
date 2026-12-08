# Premier essai apparié avec un modèle local

Le pilote compare les mêmes sept questions sur le décodeur compressé CVA6
avec les trois paquets définis en [#246](agent-evaluation-pilot.md).
La configuration utilise Qwen2.5-Coder-0.5B-Instruct Q4_K_M et llama.cpp
sur CPU. Ce modèle a été retenu pour pouvoir exécuter les conditions dans
le Cloud sans service d'inférence externe.

Les conditions utilisent une génération gloutonne, la même graine de
génération, le même schéma de réponse et les mêmes plafonds de 32 768 tokens
d'entrée et 2 048 de sortie. Chaque requête contient uniquement les messages
du pilote et son paquet. Le cache de prompts est désactivé. Les compteurs
de tokens proviennent du serveur. L'ordre des conditions est fixé par
tirage avec la graine 249 et les questions sont préparées avec la graine 246.

## Reproduction

Utiliser l'archive `llama-b13072-bin-ubuntu-x64.tar.gz` de
[llama.cpp b13072](https://github.com/ggml-org/llama.cpp/releases/tag/b13072),
SHA-256 `0480ff05e12f124999d0a00b2786026910b559f30973178c88272030afac5d38`.
Le fichier du modèle
[`qwen2.5-coder-0.5b-instruct-q4_k_m.gguf`](https://huggingface.co/Qwen/Qwen2.5-Coder-0.5B-Instruct-GGUF/blob/ebb2015119c907b064c512bf053e945850b5875f/qwen2.5-coder-0.5b-instruct-q4_k_m.gguf)
a pour SHA-256 `1d9614638d18024d0fbb36575a15f1302a3adf044df10345688ec4f6e1c4ff32`.

```sh
python -m scripts.run_agent_pilot_pr246 prepare \
  --source-root upstream_cva6 --out /tmp/rtl-packets --seed 246
llama-server --model /tmp/model.gguf --host 127.0.0.1 --port 19331 \
  --parallel 1 --threads 3 --ctx-size 32768 --n-gpu-layers 0 \
  --no-warmup --no-cache-prompt
```

Dans un autre processus, lancer les trois requêtes.

```sh
python -m scripts.run_local_agent_pr249 \
  --model /tmp/model.gguf --packets /tmp/rtl-packets --out /tmp/rtl-agent-results
```

La phase d'inférence est séparée des tests de CI habituels. Le fichier du
modèle ne fait pas partie du dépôt.

## Résultat observé

| Condition | Tokens d'entrée | Tokens de sortie | Réponses exactes | Réponses avec citation vérifiable |
| --- | ---: | ---: | ---: | ---: |
| RTL brut | 12 339 | 273 | 0/7 | 0/7 |
| RTL et index | 12 426 | 343 | 0/7 | 0/7 |
| RTL, index et MCP | 12 903 | 280 | 0/7 | 0/7 |

Le modèle a produit un entier `1` pour chacune des 21 réponses, y compris
les questions à réponse booléenne et la question où l'abstention était
attendue. Les trois requêtes se sont terminées normalement et le serveur
rapporte zéro token de cache. Le compteur d'affirmations causales typées
vaut zéro. Pour la question causale, l'entier retourné reste une réponse
invalide. Ce cas ne permet pas de mesurer la justesse du raisonnement causal.

Le pilote montre un échec commun aux trois conditions avec ce modèle et ces
paquets. Il laisse ouverte la mesure d'un bénéfice des connaissances MCP sur
des modèles capables de résoudre les tâches de base. Les questions qui
demandent des chiffres d'archive évaluent en partie l'accès à une information
supplémentaire. Une mesure de raisonnement comparée nécessitera aussi des
questions pour lesquelles les éléments pertinents sont accessibles dans
chaque condition.

Les [réponses brutes et les scores](../benchmarks/runs/local-agent-pr249)
sont conservés sans réparation des valeurs. Le test de réconciliation
revérifie les compteurs rapportés, le résultat de la notation et
l'identité des paramètres à partir des réponses archivées.
