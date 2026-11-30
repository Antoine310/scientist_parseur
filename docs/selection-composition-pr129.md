# PR129 - Selection composition

Base post-fusion #128 `9890a396880e46f36a40319afee00ca9866cf1a3`, CI push 46310206602, 50/50, artefacts 15329951537 et 15330185553 inspectes. Cloture permanente #128 : https://github.com/Antoine310/scientist_parseur/pull/128#issuecomment-7262727577. Local #128 37/37, 2590/2590, 113 Z3, 8448 vecteurs/50688 checks. Union recalculée PR95/96–101/111–125/128 : ALU 87/98, coeur 348/384. ID846 acquis, erreur de transcription anterieure rectifiee.

## Perimetre et preuves d'admission

| Famille | ALU | Core | Paires potentielles par affectation |
|---|---|---|---|
| Lecture dynamique `extract_is_signed & shift_result[bmask_a_i]` | 76 | 398 | 38 (1 gate, 32 alternatives data, 5 selector) |
| Projection enum `operator_i[0]` / `priv_lvl_q[0]` | 75 | 397,318 | 1 (position declaration-relative) |
| Mot packed `index_nodes[0]` | 77 | 399 | 5 (outer index 0, inner bits 0–4) |

AST et liens PR102 reels, pas de dependance sur les noms de signaux dans le moteur. Exact capture AST objet/instance, cible entiere, ancienne ligne flat partielle sans arête ni constante. Reutilise _Preparation, endpoint PR96, enum_definition/enum_table PR117, evaluation litterale bornee. Le domaine dynamique est exactement 5 bits unsigned sur 32 bits descendants, pas de selector hors plage pour les entrees binaires. Les roles gate/conditional_data/selector ne sont pas interchangeables. Les 32 choix sont exclusifs pour une valeur binaire donnee, pas preuve de faisabilite globale. Enum : adresse et nom qualifies, base logic unsigned jusqu'a 8 bits, table rederivee des initializers et valeurs; pas de domaine d'execution suppose. Packed : exactement logic[31:0][4:0], select litteral 0–31, copie des cinq bits avec coordonnee externe explicite. Alias, types incoherents, tags runtime, autres contextes, expressions de selector, tableaux unpacked, largeurs non prises en charge : refus. Budgets de lignes/coordonnees durs; aucun resultat tronque presente complet. Aucune promotion flat/typed/array, aucune preuve temporelle ni X/Z.

## Validation prevue (pas encore executee)

- Fixture 6 sorties: 2 gates (ordre permute), deux enums package, deux mots packed (0,31), oracle de 88 paires exactes; negatif implicite par egalite d'ensembles et roles. Corpus epingle: IDs ALU75–77 et coeur318,397–399, 44/45 paires, union conditionnelle 90/98 et352/384. Rejeu historique intact 479/254/225/477 et1199/531/668/2842, comparaison exhaustive rapports independants et mutualises PR128/129. Rapports JSON avec empreintes, refus et limites.
- 40 tests cibles attendus (2590 +40=2630 suite locale), 4096 vecteurs cocotb/24576 checks, 407 requetes Z3 CLI attendues (355 UNSAT,52 SAT avec temoins), modeles binaires locaux independants, pas equivalence du RTL reel. Conserver les campagnes historiques 50 jobs.
- Simulation/formel ne prouvent pas l'influence globale ni la couverture SV universelle. 100% residus historiques reste l'objectif; audit consolide, quatre etats, vues CLI/MCP et frontieres, NBA reel, InstanceArray/includes transitifs, PR123-PERF-OBS-01 et dettes P0/P1/P2/P3 restent ouverts. Priorisation de trois familles compatibles avant CLI/MCP (decale, pas abandonne) pour atteindre le jalon 90% ALU.
