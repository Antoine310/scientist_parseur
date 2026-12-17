# O8-A — Audit des fonctions de consultation

## Contrat et oracle figés avant les requêtes

Le [microcircuit](../benchmarks/o8a/design.sv) distingue trois unités de
comptage. Les sites source de store_bit sont cell_i ligne 8 et spare ligne 18.
Pour audit_top avec EXTRA=0, les instances actives sont audit_top.a.cell_i
et audit_top.b.cell_i, toutes deux issues de la ligne 8. Avec EXTRA=1,
audit_top.optional_lane.spare s'ajoute. Le commentaire ligne 20 n'est
jamais une instance. Une égalité de cardinalité ne valide pas les identités.

- Interface de store_bit, entrées clk, en, d et sortie q. INV vaut zéro
  par défaut et un dans les deux channel. Ne pas confondre défaut et valeur effective.
- Écriture de q ligne 4 sous en sur front montant de clk. Le nom local
  clk est relié à ca via a et cb via b. Les deux noms q ne désignent pas
  le même registre physique. Une requête sur ghost doit rester distincte.
- mid relie a.q à b.d. Une modification de store_bit concerne les définitions
  channel et audit_top par instanciation transitive. Ne pas conclure
  qu'elle change result, ni qu'une traversée ca vers cb prouve une faute CDC.

Observer séparément la CLI structurelle RTLPrep de #450 et hdl-kgraph
7b77bab5 par défaut. Pour HDLxGraph, examiner le code de récupération
et les prérequis, sans modèle ni inférence. Conserver les incompatibilités.
Ce contrôle local ne reproduit pas les benchmarks externes O8-F.
