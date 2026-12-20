"""Public French questions. 'drive' is the exact stimulus shown and simulated."""
from dataclasses import dataclass

COMMON="""Tu étudies un module complet de CVA6 sous sa forme RTL ou sous une description de ses effets. Prédis les valeurs des ports après stabilisation en logique binaire, même si les données sont invalides ou si le comportement paraît contre-intuitif. Les commentaires ne font pas foi. Les entrées non indiquées valent zéro, rst_ni=1 si présent. Les affectations successives conservent les entrées précédentes. Les champs sont non signés sauf mention contraire. Un booléen se note 0 ou 1. Chaque masque de ports vaut bit0 + 2×bit1. N'utilise aucun outil. Donne seulement un tableau JSON plat d'entiers décimaux, dans l'ordre demandé, sans texte."""
CONTEXT={
'D':"""Instance cv64a6_imafdc_sv39. XLEN=64, IS_XLEN64=1, RVS=RVU=RVF=RVD=RVA=ZKN=CvxifEn=DebugEn=TvalEn=SoftwareInterruptEn=1, RVH=RVZCMT=RVZCMP=EnableAccelerator=0, tous Sdtrig*=0. O désigne instruction_o, X désigne O.ex, flow désigne is_control_flow_instr_o. Le mot J est instruction_i, bit 0 à droite. Champs RISC-V usuels, rd [11:7], funct3 [14:12], rs1 [19:15], rs2 [24:20], immédiat I [31:20], opcode [6:0]. Opcodes en hexadécimal OpImm=13, Branch=63, System=73, Jalr=67, Jal=6f, Madd=43, Msub=47, Nmadd=4f, Nmsub=4b. Les codes fu sont NONE=0, ALU=3, CTRL_FLOW=4, CSR=6, CVXIF=9. Causes ILLEGAL_INSTR=2, BREAKPOINT=3, DEBUG_REQUEST=24. IRQ_M_TIMER=7, IRQ_M_EXT=11. INTERRUPTS reprend le numéro de chaque IRQ avec le bit 63 en plus. Le privilège initial est U (0).""",
'C':"""Instance cv64a6_imafdc_sv39. XLEN=64, NrCommitPorts=2, RVA=FpPresent=RVS=TvalEn=1, RVH=RVZCMP=0, tous Sdtrig*=0, DCacheType=WT. Pour les opérations utilisées ici, is_amo est vrai uniquement pour AMO_ADDD, is_rd_fpr uniquement pour FADD, fd_changes_rd_state est faux pour FCVT_F2I et vrai pour FADD. I0 et I1 désignent commit_instr_i[0] et [1]. A, G, F désignent respectivement les masques commit_ack_o, we_gpr_o, we_fpr_o. X désigne exception_o. Un port acquitté est un bit de A à 1. On observe les signaux du module, même sans écriture architecturale effective."""}

@dataclass(frozen=True)
class Case:
    key:str
    title:str
    drive:str
    problem:str
    fields:str
    def question(self):
        return ("État des entrées en SystemVerilog après l'initialisation commune\n"+self.drive+
                "\n\n"+self.problem+"\nOrdre des entiers demandés\n"+self.fields)
    @property
    def n(self):return len(self.fields.split(','))

both="""commit_instr_i[0].valid=1; commit_instr_i[1].valid=1;"""
alu1="""commit_instr_i[1].fu=ALU; commit_instr_i[1].op=ADD;"""
cases=[
Case('D1','Opérandes et résultat d’une addition',"""instruction_i=32'hFF468313;""",
"""Un exécuteur lit x[k]=100+2k pour k>0, x[0]=0 et additionne x[O.rs1] et O.result signé si O.use_imm vaut 1, sinon x[O.rs1] et x[O.rs2]. Que reçoit-il, et quelle somme calcule-t-il ?""",
"O.rs1, O.rd, O.use_imm, O.result signé, somme"),
Case('C1','Un store qui attend la LSU',both+"""
commit_instr_i[0].fu=STORE; commit_instr_i[0].op=SW;
"""+alu1,
"""On échantillonne une fois, puis on passe seulement commit_lsu_ready_i à 1 et on échantillonne à nouveau. Quels acquittements et validations d'écriture voit-on ?""",
"A avant, G avant, commit_lsu_o avant, A après, G après, commit_lsu_o après"),
Case('D2','Deux cibles de branchement',"""pc_i=4096; instruction_i=32'hFC971BE3;""",
"""On compare deux passages. En B on inverse seulement le bit 7 du mot de A. Le calculateur de cible ajoute O.result signé au PC quand flow=1. Les registres x[14]=12 et x[9]=7, les autres valent 0. Le PC suivant est la cible si le test porté par O.op réussit, PC+4 sinon.""",
"O.rs1 en A, O.rs2 en A, O.result signé en A, PC suivant en A, O.result signé en B, PC suivant en B"),
Case('C2','Retour d’une opération atomique',both+"""
commit_instr_i[0].fu=STORE; commit_instr_i[0].op=AMO_ADDD;
commit_instr_i[0].result=57; amo_resp_i.result=93; commit_lsu_ready_i=1;
"""+alu1,
"""Comparer le cycle d'attente et le cycle de réponse où seul amo_resp_i.ack devient 1. Le second port peut-il avancer ? On lit wdata même si son écriture est inhibée.""",
"A attente, G attente, amo_valid_commit_o attente, wdata_o[0] attente, A réponse, G réponse, commit_lsu_o réponse, flush_commit_o réponse, wdata_o[0] réponse"),
Case('D3','Un bit réservé et le coprocesseur',"""instruction_i=32'hFDA303E7;""",
"""A est le mot donné. En B on force son champ funct3 à 3, sans changer les autres bits. Observe le routage, la donnée et le statut d'exception final, y compris si X.valid vaut 0.""",
"O.fu A, O.result signé A, flow A, O.fu B, O.rs2 B, O.rd B, O.result signé B, O.use_imm B, flow B, X.valid B, X.cause B"),
Case('C3','Fusion des drapeaux et annulation',both+"""
commit_instr_i[0].fu=FPU; commit_instr_i[0].op=FCVT_F2I; commit_instr_i[0].ex.cause=53;
commit_instr_i[1].fu=FPU; commit_instr_i[1].op=FADD; commit_instr_i[1].ex.cause=42;""",
"""En A rien n'est annulé. En B on pose commit_drop_i=2. En C on remplace ce masque par 1. On cherche la valeur envoyée au CSR et l'effet effectif sur les registres et l'état flottant.""",
"csr_wdata_o A, G A, F A, A (masque ack) en B, csr_wdata_o B, F B, dirty_fp_state_o B, csr_wdata_o C, G C, F C, dirty_fp_state_o C"),
Case('D4','Changement de privilège sur SFENCE',"""instruction_i=32'h13368073; priv_lvl_i=riscv::PRIV_LVL_S;""",
"""Tester successivement A tel quel, B avec tvm_i=1, C en gardant tvm_i=1 mais en passant au privilège M. Pour chaque essai, observer le décodage final après toutes les surcharges. Indiquer aussi si l'opération finale est SFENCE_VMA.""",
"O.rs1 A, O.rs2 A, O.op==SFENCE_VMA en A, O.fu B, O.op==SFENCE_VMA en B, X.valid B, X.cause B, O.fu C, O.op==SFENCE_VMA en C, X.cause C"),
Case('C4','Faute CSR et exception plus ancienne',both+"""
commit_instr_i[0].fu=CSR; commit_instr_i[0].op=CSR_WRITE; commit_instr_i[0].result=52;
commit_instr_i[0].ex.tval=701; commit_instr_i[0].ex.cause=13;
csr_exception_i.valid=1; csr_exception_i.cause=2; csr_exception_i.tval=999;
csr_rdata_i=81;
"""+alu1,
"""Échantillons cumulatifs A tel quel, B avec I0.ex.valid=1, C en ajoutant halt_i=1, D en relâchant halt_i et en posant commit_drop_i=1. Suivre la cause, la donnée annexée à la faute et l'avancement du second port. Lire même les champs invalides.""",
"wdata_o[0] A, csr_wdata_o A, X.cause A, X.tval A, X.cause B, csr_wdata_o B, X.valid C, X.cause C, X.tval C, A (masque ack) en D, G D, X.valid D"),
Case('D5','Arbitrage entre arrêt, IRQ et debug',"""instruction_i=32'h00100073; pc_i=4108; priv_lvl_i=riscv::PRIV_LVL_S;
irq_ctrl_i.global_enable=1; irq_ctrl_i.mie=64'h880; irq_ctrl_i.mip=64'h880;
irq_ctrl_i.mideleg=64'h800;""",
"""Suivre les changements cumulatifs A tel quel, B avec irq_ctrl_i.sie=1, C avec en plus debug_req_i=1, D en gardant la demande et en ajoutant debug_mode_i=1, ex_i.valid=1, ex_i.cause=12, ex_i.tval=777. Pour chaque état, coder la cause par +son numéro si le bit 63 vaut 0, par −son numéro sinon. Dans les deux cas, le numéro est X.cause[5:0].""",
"cause codée A, X.tval A, cause codée B, X.tval B, cause codée C, X.tval C, cause codée D, X.tval D, O.fu D, orig_instr_o D"),
Case('C5','Quand un flush peut-il passer ?',both+"""
commit_instr_i[0].fu=CSR; commit_instr_i[0].op=SFENCE_VMA;
commit_instr_i[0].ex.tval=41; csr_exception_i.cause=2; csr_rdata_i=123;
"""+alu1,
"""Explorer les huit combinaisons indépendantes de no_st_pending_i, shared_tlb_flush_busy_i et csr_exception_i.valid. Un banc scrute les ports bruts, sans filtrer les collisions. Combien de configurations vérifient chacun des prédicats ? Les catégories peuvent se recouper. A0 et A1 sont les bits 0 et 1 de A, G0 le bit 0 de G.""",
"nombre avec A0, avec A1, avec commit_csr_o et non A0, avec G0 et non A0, avec X.valid et A0, avec sfence_vma_o et non commit_csr_o, avec wdata_o[0]==123"),
Case('D6','Exécution d’une boucle puis déroutement',"""pc_i=256; priv_lvl_i=riscv::PRIV_LVL_S;
irq_ctrl_i.global_enable=1; irq_ctrl_i.mie=64'h80;""",
"""Le banc exécute un petit programme, x5=3, x6=4 et tous les autres registres à 0. À chaque passage il fournit à instruction_i le mot hexadécimal à pc_i, 256→00530333, 260→FFF28293, 264→FE029CE3, 268→00100073. Opcode 33 est Op. Le banc compte les passages à partir de 1 et active irq_ctrl_i.mip[7] à partir du passage 8 inclus. Après chaque décodage, si X.valid, arrêter immédiatement avant d'exécuter ce mot. Sinon exécuter une opération ADD en additionnant x[O.rs1] et (O.use_imm ? O.result signé : x[O.rs2]), écrire dans x[O.rd] si rd non nul. Pour une branche NE, ajouter O.result signé au PC si les deux sources sont différentes. Avancer de 4 dans tous les autres cas. x0 reste 0. Comparer à une seconde exécution depuis le début où mip reste toujours nul. Compter le passage d'arrêt. Le numéro de cause est X.cause[5:0].""",
"passages avec IRQ, PC arrêt avec IRQ, x5 arrêt avec IRQ, x6 arrêt avec IRQ, numéro de cause avec IRQ, X.tval[7:0] avec IRQ, passages sans IRQ, PC arrêt sans IRQ, x6 arrêt sans IRQ, X.tval sans IRQ"),
Case('C6','Rejouer une file de retrait',"""amo_resp_i.result=91; csr_rdata_i=44;""",
"""Un banc remet à chaque cycle les deux premiers éléments restants d'une file sur I0 et I1, par ordre, valid=1. Place vide entièrement nulle. Voici la file initiale (fu/op, result, ex.cause) avec ex.valid toujours nul et aucune annulation.
STORE/SW 10 0 | ALU/ADD 12 0 | FPU/FADD 20 9 | FPU/FCVT_F2I 21 18 | CSR/CSR_WRITE 32 0 | STORE/AMO_ADDD 33 0 | ALU/ADD 34 0.
Il retire uniquement les éléments acquittés, tasse la file pour le cycle suivant, ignore les demandes de purge pour ce test et ne rajoute rien. Sur six cycles numérotés de 1 à 6, commit_lsu_ready_i vaut 1 dès le cycle 2, single_step_i vaut 1 seulement au cycle 3, amo_resp_i.ack vaut 1 seulement au cycle 6. À chaque cycle observer A. Sur l'ensemble des six cycles additionner séparément les valeurs de csr_wdata_o quand csr_write_fflags_o=1 et les valeurs wdata_o[p] uniquement si G[p] et A[p] valent tous deux 1. Ne pas exclure rd=0 pour ce calcul de banc.""",
"A cycle 1, A cycle 2, A cycle 3, A cycle 4, A cycle 5, A cycle 6, somme fflags, somme G acquittés, nombre d'éléments restants, nombre de cycles avec dirty_fp_state_o")
]
