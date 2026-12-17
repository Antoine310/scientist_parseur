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

## B1 — Occurrences actives par nom exact

`rtlprep.inverse_hierarchy.instances_of(index, module)` retourne les
occurrences triées par chemin, y compris les spécialisations homonymes.
Le résumé de toutes les pages compte les coordonnées complètes distinctes
(fichier, ligne, colonne), les localisations incomplètes et les racines.
Une racine n'est pas un site d'instanciation. Une coordonnée partagée ne
prouve aucune équivalence des paramètres ou des expansions de macros.

Le schéma de réponse inverse_hierarchy_v1 conserve l'index v1. Le SHA-256
du JSON canonique de l'index fixe l'instantané, y compris les chemins locaux.
La portée historique de source_fingerprint reste limitée aux sources
déclarées. Aucune vérification des includes transitifs ou de la fraîcheur
sur disque. Les index sont des artefacts de confiance explicites.
Pour poursuivre, conserver la requête et passer next_offset comme offset
et snapshot_sha256 comme snapshot. Pages de 1 à 100 lignes, 256 Kio au
maximum en JSON compact. Une ligne trop grande provoque un refus.

`python -m scripts.check_inverse_hierarchy` vérifie les deux profils
avec Slang. L'archive rtlprep-rq-o8-inverse ne conserve que les champs
portables contrôlés et les empreintes des RTL. Deux puis trois occurrences
actives, une puis deux coordonnées, conformes à l'oracle. Le test négatif
de changement de profil interdit la reprise entre ces deux index.

## B2 — Ancêtres d'une occurrence

`rtlprep.inverse_hierarchy.structural_impact(index, module, depth=8)`
suit les parents actifs sur 1 à 128 niveaux. Chaque relation livre
l'origine, l'enfant, son ancrage disponible, l'ancêtre, la distance et
la frontière. Le tri est par origine puis distance. La profondeur mesure
des liens entre instances, sans compter les scopes generate.

- `root` indique la racine atteinte, `continues` une relation suivante dans
  le parcours et `depth_limit` un parent encore à explorer.
- `known` compte les relations dans la profondeur demandée. Deux origines
  qui atteignent la même racine donnent deux témoins. `distinct_ancestors`
  ne compte cette racine qu'une fois. `depth_frontiers` compte les branches
  coupées par la profondeur, indépendamment de la pagination.
- La fin des pages peut donc laisser des branches ouvertes. Pour approfondir,
  refaire la requête depuis zéro avec une profondeur supérieure. Une racine
  indexée et un module inconnu ont zéro lien mais des statuts distincts.

`python -m scripts.check_structural_impact` retrouve les quatre ensembles
de l'oracle et les lignes de chaque traversée sur les deux profils.
L'impact est limité à la contenance hiérarchique. Les imports, includes,
effets fonctionnels, temps et domaines d'horloge ne sont pas analysés ici.

## B3 — Accès Python, CLI et MCP

Depuis la racine avec Slang 12.1, préparer une fois l'index puis interroger
sa copie en lecture seule. La commande impact décrit uniquement la hiérarchie.

```sh
python -m rtlprep index benchmarks/o8a/design.json --out reports/o8
python -m rtlprep query reports/o8/rtl_index.json instances-of store_bit
python -m rtlprep query reports/o8/rtl_index.json impact store_bit --depth 2 --limit 1
```

Le premier lien de la dernière commande relie audit_top.a.cell_i à
audit_top.a. Pour obtenir le suivant, ajouter `--offset 1 --snapshot SHA`
en remplaçant SHA par snapshot_sha256. L'empreinte fixe l'index, sans
lier le nom ni la profondeur. Garder la même requête pour parcourir
une suite de pages. Un changement de vue repart de la première page.

En MCP utiliser le même index avec `python -m rtlprep mcp --index reports/o8/rtl_index.json`.
Appel de `rtl_module` pour la première page de la même requête.

```json
{"name":"store_bit","view":"impact","depth":2,"limit":1}
```

La vue `instances` correspond à instances-of, sans depth. La vue
`summary` par défaut préserve le contrat historique. Le client fournit
offset et snapshot_sha256 pour continuer les deux nouvelles vues. Aucun
chemin de fichier ou outil EDA additionnel n'est exposé par cet appel.
En Python, utiliser instances_of ou structural_impact sur l'index chargé.

`python -m scripts.check_inverse_interfaces` compare le JSON canonique
des trois interfaces, avec un serveur stdio et le SDK MCP. Deux profils,
deux vues et trois noms (store_bit, audit_top, ghost), à une ligne par page.
Les profils donnent 10 puis 12 réponses comparées, y compris les résultats
vides. Quatre refus d'empreinte sont contrôlés par la CLI et MCP et deux
refus de profondeur par MCP. Le SDK journalise ces erreurs attendues.
Ces mesures ne quantifient pas le coût d'un agent ou sa compréhension.
