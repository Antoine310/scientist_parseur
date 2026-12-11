# Filelist du véritable cœur CVA6

Le contrat A1/G1 porte sur les entrées explicites de `core/Flist.cva6`
avec `cv32a6_imac_sv32` et le top déclaré `cva6`. Le premier import sans
liaisons refuse le premier chemin sur `${CVA6_REPO_DIR}`. Les trois
liaisons du nouvel import sont fournies par l'opérateur. Elles rendent
reproductible la préparation de la liste sans lire les variables de
l'environnement et sans lancer de script du design.

| Checkout | Révision vérifiée |
| --- | --- |
| CVA6 | `742dc82a0c706e0a3bfb98b709fd3ee06d50d12a` |
| CVFPU | `3eb6afeab2cb33f7d8689222955d0171aeb3a801` |
| HPDcache | `e8f072e117ed3282950d4d1e975f462b173f0de0` |
| Division/racine CVFPU | `86e1f558b3c95e91577c41b2fc452c86b04e85ac` |

L'oracle parcourt les deux listes officielles ligne par ligne et
réconcilie les sources avec les arbres Git, dans l'ordre exact. Chaque
blob source et lien de sous-module est vérifié. Les répertoires include
sont vérifiés comme entrées de liste. La fermeture des includes
transitifs et les paramètres effectifs du top restent à établir lors de
l'élaboration.

| Résultat Cloud | Valeur |
| --- | --- |
| Listes, dont la liste HPDcache imbriquée | 2 |
| Occurrences source, toutes distinctes | 225 |
| Répertoires include explicites | 7 |
| Macros ajoutées par les listes | 0 |
| Contrôle négatif `TARGET_CFG` absent | Refus sans manifeste |

Un relevé local donne environ 32 ms pour l'écriture et la validation du
manifeste. Le pic RSS du **processus complet**, oracle inclus, est de
15 820 Kio sur ce relevé. Ces valeurs concernent cet import. Les dettes
de mesure de performance du moteur restent ouvertes.

```sh
git clone --filter=blob:none --no-checkout https://github.com/openhwfoundation/cva6.git upstream_cva6_core
git -C upstream_cva6_core sparse-checkout set --no-cone \
  '/.gitmodules' '/core/' '/vendor/pulp-platform/' '/common/local/util/'
git -C upstream_cva6_core checkout --detach 742dc82a0c706e0a3bfb98b709fd3ee06d50d12a
git -C upstream_cva6_core submodule update --init --depth 1 -- core/cvfpu core/cache_subsystem/hpdcache
git -C upstream_cva6_core/core/cvfpu submodule update --init --depth 1 -- src/fpu_div_sqrt_mvp
python -m scripts.check_cva6_core_filelist --source-root upstream_cva6_core --out /tmp/rtlprep-cva6-filelist
```

Le manifeste désigne les arbres locaux. L'inventaire associé utilise les
chemins relatifs et empreintes afin de comparer les résultats entre
machines. Le statut de l'élaboration du cœur est `not_run` dans ce
rapport. Le prochain contrat fixe le paramétrage effectif du top et son
oracle de hiérarchie. Les détails et dettes sont dans le
[journal du lot](pilotage-lot-cva6.md).
