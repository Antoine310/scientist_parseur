# Projection hiérarchique native des cœurs CPU

La commande `hierarchy` extrait les instances actives, leurs parents
lexicaux et leurs ports déclarés directement depuis les symboles élaborés
de Slang. Les chemins d'instances et les positions de déclaration sont
lus dans les symboles. Ils couvrent les scopes generate et tableaux
d'instances exercés en test. Une instance d'interface ou un port
d'interface est distingué d'un module ou d'un port de données.

Le fichier `rtl_hierarchy.json` a son propre schéma versionné. Il expose
direction, largeur des types intégraux et coordonnées de source lorsque
disponibles. L'empreinte porte sur les entrées déclarées, avec les mêmes
limites sur les includes transitifs que le moteur historique. Le
traitement s'arrête sur échec strict d'élaboration, chemin ambigu,
forme de port non représentée ou dépassement des limites de parcours
et de sortie. Il ne sérialise aucun corps AST. Cette projection ne
fournit ni les signaux internes du module, ni les relations de
dépendance, ni la temporalité.

```sh
python -m pip install -e '.[hierarchy]'
python -m rtlprep hierarchy /tmp/rtlprep-cva6-elaboration/cv64a6_imafdc_sv39/design.json --out /tmp/rtl-hierarchy
```

L'extra facultatif utilise pyslang 12.1.0 et nanobind-backend 1.0.0 sous
Python 3.11+. Un processus séparé est soumis au timeout de la CLI.
Les plafonds du pipeline AST historique sont conservés.

## Mesure sur les configurations épinglées

| Corpus Cloud | Instances | Ports par occurrence | Taille de la projection |
| --- | ---: | ---: | ---: |
| CV32E40P PR65 | 24 | 822 | 327 633 octets |
| CVA6 `cv64a6_imafdc_sv39` | 404 | 4 121 | 1 567 732 octets |
| CVA6 `cv32a6_imac_sv32` | Refus | Refus | Aucun fichier |

CV32E40P est comparé aux 24 annotations PR65 et à une régénération
de l'index historique. Identités, parents, modules et noms et directions
des 822 ports coïncident. CVA6 RV64 est confronté aux sept ancrages
d'horloge de la #256, avec le port `hart_id_i` à 64 bits. Deux
projections identiques octet pour octet sont exécutées sur le même
checkout. Le RV32 garde ses deux diagnostics avec cette interface.
Les fixtures offrent des contrôles indépendants pour boucle generate,
tableau d'instances, modport, module manquant et budget.

Dans un relevé Cloud, le pic RSS mesuré sur CVA6 RV64 vaut 230 068 Kio
pour 0,92 s. Sur CV32E40P, l'index historique complet produit un AST de
48 628 565 octets et prend 1,27 s pour 195 756 Kio. La projection native
sur ce même cœur prend 0,27 s pour 55 848 Kio. Les charges de travail
diffèrent puisque l'index historique produit aussi un inventaire de
signaux. Ces mesures décrivent un relevé local et ne clôturent pas la
dette de performances.

```sh
python -m scripts.check_native_cpu_hierarchy \
  --cva6 upstream_cva6_core --cv32 upstream_cv32e40p_hierarchy --out /tmp/rtl-cpu-hierarchy
```
