# Écritures physiques du registre de destination de DIV

Les quatre essais #218 sont rejoués avec la même image et les mêmes profils OBI. Le banc observe l'admission ID de `DIV x3,x1,x2` à `0x110` avec le mot `0x0220c1b3` et la destination `3`, puis les ports physiques A et B du banc de registres. Les valeurs de `x3` sont échantillonnées avant le front de `dut.clk` et une nanoseconde après. Le lancement du diviseur suit l'admission ID d'un front dans les quatre essais. Le store consommateur à `0x114` est admis au front du transfert ou au suivant et produit la signature OBI `6` à `0x44`.

| Réponse initiale | Profil OBI | Admission ID | Premier changement de `x3` | `x3=6` | Transfert DIV et EX | Écritures B vers `x3` avant transfert |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1 cycle | Direct | 14 | 45 | 47 | 47 | 32 |
| 1 cycle | Avec attentes | 27 | 58 | 60 | 60 | 32 |
| 64 cycles | Direct | 14 | 45 | 47 | 78 | 63 |
| 64 cycles | Avec attentes | 90 | 121 | 123 | 123 | 32 |

Le port B est actif vers `x3` pendant le calcul. Les valeurs partielles observées comprennent `1` et `3`. Dans le cas direct retardé, `x3` contient déjà `6` pendant les 31 fronts où FINISH attend WB. Le transfert requiert `OutVld_SO && OutRdy_SI` et coïncide avec `ex_valid && ex_ready` dans ces traces. Chaque écriture physique est distinguée d'un changement de valeur et du transfert. L'écriture physique et le transfert ne suffisent pas à établir un événement de retrait architectural. Aucun conflit A/B ciblant `x3` n'est observé.

La référence de provenance est la configuration épinglée #65 avec `COREV_PULP=0` et `FPU=0`. Dans `rtl/cv32e40p_ex_stage.sv` (`488a83dc279ca11852c30e1a5d5415d5b377fa1c`), lignes 215–222, la branche du paramètre sélectionne l'autorisation physique de forwarding sans `alu_ready` ni `wb_ready`. À la ligne 474, le signal `ex_ready_o` combine ces disponibilités et d'autres conditions. Dans `rtl/cv32e40p_id_stage.sv` (`f323cbe5fdb9b2280be5d7e8a0273f1b4d8a03dd`), l'instance `register_file_i` reçoit cette voie sur le port B. La ligne 1572 transmet l'adresse vers EX. L'affectation de `pc_ex_o` aux lignes 1594–1595 est conditionnelle, donc la liaison du PC est faite par admission ID et ordre des fronts dans cette expérience. Le PC n'est pas échantillonné en EX pour DIV. Dans `rtl/cv32e40p_register_file_ff.sv` (`4d31c1277552ade8ec162869975645925d5ddb12`), les lignes 133–134 donnent la priorité locale à B. L'oracle de prochaine valeur part de `x3=0` et applique les écritures à partir des entrées observées, puis compare les vues après front et la valeur de `19 // 3`. Il contrôle aussi chaque lien entre adresse, activation, résultat du diviseur et front d'acceptation. Le contre-audit compare les deux campagnes à partir des journaux bruts et retrouve les comptes de la table.

La portée est limitée aux quatre trajectoires du cœur épinglé, sans forçage interne et avec le modèle Verilator du jalon #203. La priorité B sur A avec deux écritures concurrentes, la protection de `x0`, le cas `COREV_PULP=1` et le retrait en présence de flush restent des obligations distinctes.
