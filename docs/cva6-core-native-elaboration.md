# Élaboration stricte du cœur CVA6

Le banc utilise les [quatre checkouts épinglés](cva6-core-filelist-import.md)
de l'import du cœur, sans wrapper de substitution. Le top officiel
`cva6` prend son paramètre par défaut via `build_config` et le package
sélectionné par la filelist. Seul ce package change entre les deux
manifestes. La CI garde les diagnostics Slang 12.1 dans leur sévérité
d'origine.

| Configuration | Élaboration native | Résultat |
| --- | --- | --- |
| `cv32a6_imac_sv32` | Refus | `RangeSelectReversed` à MMU 405:115 et `IndexOOB` à TLB 321:42 |
| `cv64a6_imafdc_sv39` | Réussie | 0 erreur, 0 avertissement |

Les valeurs litigieuses observées en RV32 sont `[31:34]` sur un vecteur
descendant et le troisième élément d'un tableau de deux VPN. Le refus
porte sur l'élaboration stricte avec ce compilateur. Le comportement en
exécution du RV32 reste ouvert.

Sur RV64, 11 sélections AST natives rapprochent les ports d'horloge du
frontend, du décodage, de l'issue, de l'exécution, du LSU, du commit et du
cache write-through, ainsi que le paramètre de configuration et les types
des ports `hart_id_i`, `noc_req_o` et `noc_resp_i`. L'oracle fixe les
identités hiérarchiques et les positions de déclaration à partir des
sources épinglées. La portée du cache writeback alternatif ne produit
aucun objet pour ce contrôle ciblé.

L'export de six corps d'instances atteint au moins **268 435 457 octets**,
au-delà du budget AST courant de **256 Mio**. Le runner arrête cet export
dès le premier octet excédentaire, sans stocker le flux volumineux.
L'essai exploratoire antérieur avait laissé un JSON de 606 921 793 octets
qui a saturé le stockage local puis a été supprimé. L'admission bornée
est testée indépendamment du statut de l'élaboration. L'index et le graphe
complets RV64 restent à établir.

```sh
python -m scripts.check_cva6_core_elaboration \
  --source-root upstream_cva6_core --out /tmp/rtlprep-cva6-elaboration
```
