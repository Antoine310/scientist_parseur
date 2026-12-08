# Premières signatures architecturales communes à CV32E40P et CVA6

Le banc reprend les deux images binaires de [#203](core-boot-pr203.md).
Elles exécutent des additions suivies d'un store de mot puis se terminent
par une boucle. L'oracle existant interprète les mots des images et
produit les octets de signature attendus. Les additions modulo et le
store du mot de poids faible donnent la même signature dans le domaine
des valeurs étudié sur RV32 et RV64.

L'adaptateur SystemVerilog instancie le top officiel `cva6`, branche
ses types d'interface AXI et fournit une ROM à `0x80000000`. Il accepte
une lecture en vol avec ses beats, et collecte séparément l'adresse
et les données du store. Le contrôle Python rapproche les identifiants,
l'ordre des beats, les octets renvoyés par la ROM, l'adresse du store,
le masque et les octets effectivement écrits. Il refait le calcul
ISA indépendamment du modèle RTL. Le contrôle négatif inverse un
octet dans une **copie du journal** et doit échouer à la comparaison
de signature. Les fichiers RTL officiels restent épinglés.

| Programme #203 | Signature CV32E40P OBI certifiée | Signature CVA6 RV64 AXI rejouée |
| --- | --- | --- |
| `add_subtract_immediate` | `0x40 ← 0x00000004` | `0x40 ← 0x00000004` |
| `change_addend` | `0x40 ← 0x00000005` | `0x40 ← 0x00000005` |

Sur le rejeu Cloud CVA6, chaque scénario donne deux requêtes de lecture
et quatre beats. AW et W sont acceptés au cycle 274, et B au cycle 276.
Les quatre octets de poids faible sont validés par le masque `0x0f`.
L'arrêt surveillé est 12 cycles après B. Les cycles sont des observations
du banc, lues après reset, avec son profil de latence. La comparaison
entre architectures porte sur la signature, avec des interfaces et
des adresses de boot différentes.

Le build Verilator 5.040 utilise `-Wno-fatal` et garde le journal et
les catégories d'avertissements. Le banc couvre deux traces dirigées,
la ROM et un store. L'observation d'un accusé de réception mémoire
ne qualifie ni le retrait de l'instruction, ni le protocole AXI dans
sa généralité. Les requêtes d'instruction ne sont pas assimilées à
une trace de retrait. Les effets de branche, les loads, les exceptions
et les autres profils de latence restent ouverts.

```sh
python -m scripts.run_cva6_boot_signature \
  --source-root upstream_cva6_core --out /tmp/rtlprep-cva6-boot
```
