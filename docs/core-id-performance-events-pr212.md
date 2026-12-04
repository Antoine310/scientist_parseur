# Événements de performance de l'étage ID sur le cœur entier

Le banc du cœur épinglé observe les entrées du calcul de `minstret` dans `cv32e40p_id_stage`, puis ses sorties d'événements sur le même front gated. Le contrat prend le PC et le mot en ID, les signaux validité, décodage, illégalité, EBREAK et ECALL, ainsi que l'ancien événement de branchement et la décision EX. Les équations sont liées aux lignes 1639 et 1659–1667 du blob officiel de l'étage ID. Les valeurs après la mise à jour couvrent `minstret`, load, store, jump, branch et branch taken.

L'oracle compare le préfixe de PC et de mots associés aux événements avec quatre images dirigées. Les essais branchement pris et non pris discriminent le PC de chute, et l'événement de direction est relu au cycle suivant. L'expérience ECALL fournit une exclusion qualifiée à `0x110` dans chaque profil de bus. Le mot ECALL reste présenté pendant plusieurs cycles. Ces présentations sont comptées séparément de l'unique exclusion qualifiée. Dans le témoin NOP, `0x110` émet un événement admis.

Les huit journaux Verilator 5.040 concordent sur 350 fronts et 110 événements admis. Le contrat documente les événements que le RTL dérive de l'émission en ID. Il ne couvre ni l'état complet des registres au retrait, ni un protocole architectural de retrait indépendant. Le prochain jalon peut confronter l'impulsion enregistrée au CSR `minstret`, y compris quand son incrément est inhibé.

Les vingt-huit essais de bus hérités ont été rejoués sur la même compilation. Deux tests ciblés et 3 820 tests Python réussissent, dix sont ignorés.
