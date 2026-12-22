# H15 · Tables réversibles sur les trois fichiers CVA6

Parent #541, 005715034cf41d49a2102a7bd3ddd1a4b28e81ca. Contrôle de
format sur le même corpus de développement que [H14](h14-cva6.md).
Les sélections thématiques H13 restent distinctes. Aucun appel de modèle.

## Mesure hors ligne

Les 12 questions et l'introduction sont identiques dans les trois bras.
Les empreintes et coûts locaux des 24 entrées A et E correspondent au
plan H14. Le contexte de chaque bras est fixe. cl100k_base compte chaque
message en entier sans cache ni enveloppe API.

| Corps | Tokens du contexte seul | Total des 12 entrées |
|---|---:|---:|
| A · trois fichiers numérotés | 23 828 | 289 440 |
| E · JSON natif H14 et légende | 43 487 | 525 348 |
| F · tables et légende | 17 488 | 213 360 |

F économise 76 080 tokens face à A (26,29 %) et 311 988 face à E
(59,39 %). Les tables seules prennent 17 312 tokens. Sans numéros de
ligne mais avec les noms de fichiers, le corps RTL prend 21 788 tokens.
F avec légende reste 19,74 % plus court sur les corps seuls. Cette
variante change la tâche de citation et reste un contrôle de taille.

## Ce qui est conservé

Le périmètre est celui du rapport H14 pour scoreboard.sv, issue_stage.sv
et issue_read_operands.sv. Aucun filtrage par sujet. Les 151 connexions
(dont 22 exclusions), 138 faits et 13 décisions (dont un refus) restent
dans F. Le décodage autonome restitue les 144 620 octets JSON canoniques,
SHA-256 639e543fa07c66730e09fa075b1db5252d91fa2c00138968eccf089bca226850.
Ce contrôle est plus strict qu'une comparaison de compteurs. Il inclut
les références externes, la provenance, l'ordre des tableaux et les
occurrences répétées. Le contre-contrôle physique H14 sur le résultat
décodé reproduit les 36 indicateurs d'ancrage (26 intersections, 5/12
questions avec trois intersections). Il partage le rapport source.

Exemple de lecture d'une ligne de port réelle, avec son en-tête

```text
PORT [{"direction":"In","flow":"parent_to_child","four_state":true,"instance":"cva6.issue_stage_i.i_issue_read_operands","parent":"cva6.issue_stage_i","signed":false,"writers":[]},["port","signal","source","status","width","slot","_index","consumer_symbol","producer_symbol","readers"]]
["clk_i",".clk_i",[190,258,8],"neither",1,1880,0,"C3","P3",[]]
```

Le signal est relatif au parent. P3 et C3 désignent le symbole 3 dans
deux instances distinctes. Les champs communs sont écrits une fois par
bloc. Les positions d'origine maintiennent l'ordre des ports. Les gardes
et informations temporelles identiques sont mutualisées par instance.
Les tableaux de tokens restent explicites si une séparation par espaces
serait ambiguë. Les décisions identiques gardent toutes leurs clés.

## Reproduction

Reprendre P, R et RANKS de H14. Le constructeur vérifie les sources
et rapports épinglés puis décode sans accès au RTL ni au corrigé.
Le barème intervient uniquement dans l'audit après décodage.

```sh
python -m scripts.h15_compare "$P" "$R" "$RANKS" > /tmp/h15-plan.json
cmp /tmp/h15-plan.json benchmarks/h15/plan.json
python -m pytest -q tests/test_h13.py tests/test_h14.py tests/test_h15.py
```

La réversibilité porte sur E, pas sur les fichiers RTL. Les lacunes de
E subsistent. Les renvois et colonnes peuvent accroître le travail du
modèle. La taille des sorties, les erreurs, les citations, la latence et
le coût fournisseur restent inconnus. Prochaine expérience sous budget
explicite, comparer A, E et F sur les mêmes questions et distinguer le
coût de construction. Confirmer ensuite sur un corpus indépendant.
