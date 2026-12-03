# PR147 — Multiplexeurs enum commandés par une sélection hors capture

La [clôture #146](https://github.com/Antoine310/scientist_parseur/pull/146#issuecomment-7350808522) fixe le point de départ. Le census PR102 recense 18 occurrences prioritaires hors flat et PR146 publie 30 reçus syntaxiques. PR147 interprète les cinq conditions de mux de cette population. L'identité repose sur les pointeurs AST du même run et le rejeu exact du census. Le nom de fichier et la ligne servent à l'oracle de régression du corpus.

| Site CV32E40P épinglé | Condition | Destination | Si vrai | Si faux |
|---|---|---|---|---|
| aligner 223 | `branch_addr_i[1]` | `next_state` | `BRANCH_MISALIGNED` (3) | `ALIGNED32` (0) |
| decoder 2482 | `instr_rdata_i[25]` | `alu_operator_o` | `ALU_PCKHI` (57) | `ALU_PCKLO` (56) |
| decoder 2489 | `instr_rdata_i[25]` | `alu_operator_o` | `ALU_PCKHI` (57) | `ALU_PCKLO` (56) |
| decoder 2777 | `instr_rdata_i[19:15] == 5'b0` | `csr_op` | `CSR_OP_READ` (0) | `CSR_OP_SET` (2) |
| decoder 2778 | `instr_rdata_i[19:15] == 5'b0` | `csr_op` | `CSR_OP_READ` (0) | `CSR_OP_CLEAR` (3) |

## Contrat

Un candidat requiert une affectation bloquante simple en `AlwaysComb`, une cible entière résolue par déclaration et une condition unique. La condition admise est une sélection littérale d'un bit `logic` ou l'égalité d'une tranche descendante avec un littéral binaire de même largeur, converti de `bit` vers `logic`. La tranche est bornée à huit bits. Les branches sont des membres de la même déclaration enum que la cible. Les deux formes d'enum sont un typedef direct de package et un enum anonyme immédiat de l'instance. Les membres anonymes implicites sont corroborés par leur ordre de déclaration et leur valeur exportée.

Chaque résultat conserve le reçu PR146, les pointeurs de la condition, de la sélection, de la cible, de la déclaration enum et des branches. Les ancêtres procéduraux restent des faits syntaxiques. La table donne le résultat du RHS par encodage binaire du champ sélectionné. Les deux sites de pack restent deux occurrences. Un reçu de cette famille qui échoue au contrat garde sa raison de refus. Le runner vérifie les empreintes des trois entrées et, en CI, l'égalité exacte du rapport frère PR146.

La valeur du RHS vaut au site si celui-ci est évalué. La faisabilité des gardes englobantes, la priorité des écritures, l'influence fonctionnelle, la valeur finale et les cycles restent à établir. X/Z est hors du domaine binaire. Les dénominateurs PR95, le flat historique, la capture PR102 et les autres populations PR146 conservent leurs contrats. `PR146-OMISSION-SEMANTICS-01` reste ouverte pour les sept sites d'arguments d'appel, le champ de pattern structuré et les cinq cibles refusées. `PR147-ENUM-MUX-SCOPE-01` suit les autres formes de guards, la sémantique quatre états, la confrontation au RTL original et la composition des contextes d'exécution.

## Validations reproductibles

- Oracle de corpus établi à partir des cinq lignes du RTL épinglé et des déclarations enum. Les tables, les coordonnées de contrôle et les membres sont vérifiés indépendamment sur 70 valuations par corpus.
- Fixture SystemVerilog distincte avec cinq sites admis et un refus pour l'égalité à quatre états. Cocotb et Verilator couvrent 512 vecteurs et 2 560 contrôles de sortie, dont des variations des bits hors champ et une écriture ultérieure sur l'état.
- Quatre comparaisons Z3 de modèles locaux et quatre témoins attendus pour les modèles mutants. La preuve porte sur ces modèles binaires. L'élaboration et l'oracle statique de corpus portent sur le RTL officiel, la simulation sur la fixture.

```bash
python -m pytest -q tests/test_omitted_enum_mux_pr147.py
python -m pytest -q
python -m scripts.run_omitted_enum_mux_pr147 --out reports/pr147
python -m scripts.prove_omitted_enum_mux_pr147 --out reports/pr147-formal
```
