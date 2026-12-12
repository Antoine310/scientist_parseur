# Deux lots moteur après #309

Référence f4af1b2271781e784e82cffcbdc624f14ab4f9ac. Oracles fixés
avant les adaptateurs, sur fixtures propres et corpus immuables.
Numéros indicatifs. Regrouper les jalons qui partagent un oracle et une
même validation. Chaque PR garde les 50 jobs. Aucune clôture de dette
globale par un contrôle local.

## Lot structure et mesure (A/B/C/D/F/G/K)

- PR127-GEN-ARRAY-01 et PR52-HIER-01. Index optionnel avec identité
  d'origine pour array_bounds de #307. Sept instances, quinze ports,
  quinze nets ou variables. Bijection avec les six alias XML et le top.
  Corrompre une seule plage, conserver le top et les trois éléments
  indépendants. Aucun descendant refusé ne reçoit de pointeur. Le graphe
  global garde son refus et le statut reste partiel. Budget du parcours v1.
- Même dette, vectorisation. Pour trois voies de deux puis trois bits,
  le mot de rang j contient les bits W*j à W*j+W-1, élément 3+j
  sur [5:3], 4-j sur [2:4]. Vérifier par Verilator. Refuser les
  recouvrements et les sélections arbitraires. Ne jamais utiliser le rang JSON.
- Fidélité. Sur le complément de #301 les 256 couples de nibbles
  doivent distinguer un complément de la copie et des deux constantes.
  Contrôle C.J de #308 inchangé, une seule polarité reste insuffisante.
- Bilan générique. Rapprocher familles, références, présences et
  observations sans fusionner les configurations. Refuser toute altération
  du dénominateur, des totaux ou du rattachement d'une preuve.

## Lot sémantique (B/C/D/F/K)

PR65-PATH-01 et PR31-EVENT-01. Composer des chemins binaires sur
une chaîne à deux modules. Le premier calcule un complément, le second
échantillonne sous gardes imbriquées. Un second writer du même processus
a priorité. Oracle manuel par table complète des valeurs binaires, puis
simulation de plusieurs fronts. Détecter polarité ou priorité mutée, entrée
absente, cycle combinatoire, alias ambigu et concurrence interprocessus.
Les cycles annoncés devront distinguer valeurs pré-front et post-NBA.
Budget borné, refus explicites. Aucune inférence de causalité globale.
