# Opérande d'un consommateur immédiat de DIV

Le cœur CV32E40P épinglé exécute les deux images ci-dessous sous deux délais OBI et deux profils de bus. L'image immédiate place `ADDI x4,x3,7` après `DIV x3,x1,x2` avec `x1=19` et `x2=3`. L'image espacée intercale deux NOP. Les huit essais lisent les adresses de registre et la sélection du mux A à l'admission ID, la valeur brute de la banque, les valeurs offertes en EX et WB, puis l'opérande mémorisé par EX au même front. Le store signature écrit `19 // 3 + 7 = 13` à `0x44`.

| Consommateur | Réponse du premier store | Profil | Transfert DIV | Admission ADDI | Lecture brute | Source du mux A | Opérande EX |
| --- | --- | --- | ---: | ---: | ---: | --- | ---: |
| Immédiat | 1 cycle | Direct | 47 | 47 | 3 | EX | 6 |
| Immédiat | 1 cycle | Avec attentes | 60 | 61 | 6 | Registre | 6 |
| Immédiat | 64 cycles | Direct | 78 | 78 | 6 | EX | 6 |
| Immédiat | 64 cycles | Avec attentes | 123 | 123 | 3 | EX | 6 |
| Espacé | 1 cycle | Direct | 47 | 49 | 6 | Registre | 6 |
| Espacé | 1 cycle | Avec attentes | 60 | 63 | 6 | Registre | 6 |
| Espacé | 64 cycles | Direct | 78 | 80 | 6 | Registre | 6 |
| Espacé | 64 cycles | Avec attentes | 123 | 125 | 6 | Registre | 6 |

Le mux choisit EX dans les trois essais où ADDI est admis au front même du transfert DIV. Dans deux de ces essais, les deux entrées diffèrent. Dans l'essai direct à réponse retardée, elles valent déjà toutes deux 6 et la branche sélectionnée reste EX. C'est un témoin où la sélection constatée et l'effet observable de sa valeur doivent être renseignés séparément. Avec les deux NOP, la lecture brute fournit 6 dans tous les cas de l'image espacée. Le contraste garde l'image fixe dans chaque comparaison de délai OBI et change uniquement l'écart d'instructions entre les deux images.

Le blob officiel `cv32e40p_controller.sv` (`d1c86d6c849e0cc4f41899f0db091866a1ed69ff`) sélectionne les sources sur les lignes 1395–1420. `cv32e40p_id_stage.sv` (`f323cbe5fdb9b2280be5d7e8a0273f1b4d8a03dd`) raccorde l'adresse et les comparaisons aux lignes 520–549, les valeurs au mux aux lignes 617–624 et l'opérande EX à la ligne 1518. Le code `SEL_REGFILE=0` et `SEL_FW_EX=1` est dans le package épinglé aux lignes 605–606. L'oracle de données confronte la source mesurée, le quotient entier, l'immédiat du mot d'instruction, le transfert et la signature. Le contre-audit reconstruit les cas de sélection, de différence et de même valeur depuis les journaux. Aucun signal interne n'est forcé.

La portée est le chemin d'opérande A de ces huit expériences. Les chemins WB, B et C, les flush et la trace architecturale de retrait restent à traiter. Ces trajectoires donnent un témoin de sélection EX et une différence de valeur sur deux cas, avec une propriété causale sous intervention à étudier séparément.
