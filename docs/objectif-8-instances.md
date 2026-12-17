# O8-B — Recherche inverse et impact structurel potentiel

## Contrat préalable du lot

Référence [O8-A](objectif-8-audit.md), index v1 Slang de la #451.
Trois étapes indépendamment vérifiables. Utiliser uniquement les instances
élaborées présentes dans l'index. Le dénominateur des sites syntaxiques
inactifs reste inconnu. Ne pas deviner leur cause d'exclusion.

1. Partir d'un nom exact de module. Donner les chemins complets, parents
   lexicaux, scopes generate, coordonnées d'instanciation et de définition
   disponibles. Séparer top, nom inconnu et coordonnées incomplètes.
2. Pour chaque occurrence, parcourir ses ancêtres actifs par les parents
   d'instance. Compter les relations et les ancêtres distincts séparément.
   Préserver les chemins multiples. Aucune propagation fonctionnelle inférée.
3. Vérifier la parité Python, CLI et MCP en lecture seule. Pagination
   stable sur le même instantané, limites et refus visibles.

## Oracle manuel avant implémentation

Les chemins ci-dessous sont relatifs à audit_top. Coordonnées comptées
à partir de 1. Pour store_bit, définition ligne 1 et deux instances
a.cell_i et b.cell_i à la même coordonnée ligne 8 colonne 24 dans les
deux profils. Avec EXTRA=1, ajouter optional_lane.spare ligne 18,
dont le parent est audit_top. Le bloc optional_lane ne constitue pas
un module. Avec EXTRA=0, spare ne doit figurer dans aucune réponse.

| EXTRA | Occurrences | Coordonnées distinctes | Relations à profondeur 1 / 2 | Ancêtres distincts à profondeur 2 |
|---|---:|---:|---:|---:|
| 0 | 2 | 1 | 2 / 4 | 3 |
| 1 | 3 | 2 | 3 / 5 | 3 |

Pour chaque cell_i, attendre d'abord son channel (a ou b), puis
audit_top. Pour spare, attendre uniquement audit_top. À profondeur 1,
deux branches restent à explorer dans chaque profil. Pour audit_top
lui-même, attendre une racine et aucun ancêtre. Pour ghost, aucun
résultat dans l'index. Rejeter les identités dupliquées, parents
incohérents, cycles et désaccords entre modules et instances. Vérifier
aussi l'ordre après permutation et la non-confusion des profils.
