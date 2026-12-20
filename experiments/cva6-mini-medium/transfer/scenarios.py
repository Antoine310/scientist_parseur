"""New functional probes. The same row data drives the simulator and the problem."""
from dataclasses import dataclass

INFO={
 'B':"CVA6. VLEN=XLEN=64, RVZCMT=RVH=0, RVC=TvalEn=1. op_is_branch est vrai uniquement pour EQ et NE parmi ces entrées. Codes cf et cf_type NoCF=0, Branch=1, Jump=2, JumpR=3, Return=4. INSTR_ADDR_MISALIGNED=0.",
 'T':"CVA6. Configuration de test, DcacheFlushOnFence=0, DcacheFlushOnFenceI=1, RVS=RVA=DebugEn=1, RVH=0.",
 'R':"CVA6. NR_SB_ENTRIES=8, TRANS_ID_BITS=3, REG_ADDR_SIZE=5. Les masques sont des entiers non signés, bit 0 à droite.",
 'L':"CVA6. Chaque entrée porte un champ valid de 1 bit, un identifiant trans_id de 3 bits et les champs is_speculative_load et is_speculative_load_miss de 1 bit. Le banc présente les stimuli tels quels, y compris si ready_o=0.",
 'M':"CVA6. XLEN=64, IS_XLEN64=1, RVB=1, TRANS_ID_BITS=3. Opérandes en complément à deux sur 64 bits. ADD est un code d’opération distinct de toutes les multiplications.",
 'I':"Ibex. CounterWidth=36, ProvideValUpd=1, FPGA_XILINX non défini. Les mots de 32 bits sont non signés."
}
WHEN={'B':'comb','R':'comb','T':'before','L':'before','M':'after','I':'after'}
CLOCK={
 'comb':"Chaque ligne est un essai combinatoire indépendant. Observer après stabilisation.",
 'before':"Partir d’un reset actif bas effectué puis relâché. Chaque ligne représente un cycle. Observer les sorties stabilisées APRÈS application des entrées mais JUSTE AVANT le front montant du cycle, puis effectuer ce front avant la ligne suivante.",
 'after':"Partir d’un reset actif bas effectué puis relâché. Chaque ligne représente un cycle. Observer les sorties stabilisées juste APRÈS le front montant de chaque ligne."
}
@dataclass(frozen=True)
class Scenario:
    key:str
    name:str
    columns:str
    rows:tuple
    probes:str
    @property
    def letter(self):return self.key[0]
    def question(self):
        return '\n'.join([INFO[self.letter],CLOCK[WHEN[self.letter]],
          "Les entrées absentes valent zéro à chaque ligne, sauf rst_ni=1. Valeurs décimales ou symboles du RTL. Lire les données même si un bit de validité est nul.",
          "Colonnes d’entrée dans l’ordre",self.columns,"Lignes successives",
          *[' '.join(str(x) for x in row) for row in self.rows],
          "À chaque ligne, calculer dans cet ordre les valeurs suivantes, en décimal. $signed demande le résultat en entier signé, les autres valeurs sont non signées.",
          self.probes,"Concaténer les séries ligne par ligne en un seul tableau JSON plat d’entiers, sans texte."])
B="fu_data_i.operation pc_i fu_data_i.operand_a fu_data_i.imm branch_valid_i branch_comp_res_i is_compressed_instr_i branch_predict_i.valid branch_predict_i.cf branch_predict_i.predict_address"
T="fence_i fence_i_i flush_dcache_ack_i sfence_vma_i ex_valid_i set_debug_pc_i halt_csr_i resolved_branch_i.is_mispredict"
R="rs_i rs_fpr_i issue_pointer_i still_issued_i rd_fpr_i rd_i[0] rd_i[1] rd_i[2] rd_i[3] rd_i[4] rd_i[5] rd_i[6] rd_i[7]"
L="lsu_req_valid_i lsu_req_i.valid lsu_req_i.trans_id lsu_req_i.is_speculative_load resolved_branch_i.valid resolved_branch_i.is_mispredict pop_ld_i pop_st_i flush_i"
M="operation_i operand_a_i operand_b_i trans_id_i mult_valid_i"
I="counter_we_i counterh_we_i counter_inc_i counter_val_i"
def S(k,name,columns,lines,probes):
    rows=tuple(tuple(line.split()) for line in lines.split('|'))
    assert all(len(row)==len(columns.split()) for row in rows), k
    assert len(rows)*len(probes.split())<=32
    return Scenario(k,name,columns,rows,probes)
cases=[
 S('B1','Branche prise puis non prise',B,
 'NE 4096 0 -18 1 1 1 0 Branch 999 | NE 4096 0 -18 1 0 1 1 Branch 4078',
 'branch_result_o resolved_branch_o.target_address resolved_branch_o.is_mispredict branch_exception_o.tval'),
 S('B2','Retour indirect et bit bas',B,
 'JALR 264 1001 -6 1 1 0 1 Return 995 | JALR 264 1001 -6 1 1 0 1 NoCF 994 | JALR 264 1001 -6 1 1 1 0 NoCF 994',
 'resolved_branch_o.target_address resolved_branch_o.cf_type resolved_branch_o.is_mispredict branch_result_o'),
 S('B3','Cible invalide et adresse signalée',B,
 'JALR 122 73 4 0 1 1 1 Jump 0 | EQ 256 73 6 1 0 0 0 Branch 262 | NE 260 0 6 1 1 0 1 NoCF 266',
 'resolve_branch_o resolved_branch_o.target_address resolved_branch_o.is_mispredict branch_exception_o.valid branch_exception_o.tval'),
 S('B4','Entrées concurrentes du prédicteur',B,
 'JALR 98 52 -7 1 0 1 1 Return 46 | EQ 86 0 -24 1 1 0 0 Branch 68 | JALR 142 47 4 1 1 0 1 Jump 50 | NE 146 0 10 0 1 0 1 Return 156',
 'resolved_branch_o.target_address resolved_branch_o.cf_type resolved_branch_o.is_mispredict branch_exception_o.tval'),
 S('T1','Mauvaise prédiction puis exception',T,
 '0 0 0 0 0 0 0 1 | 1 0 0 0 1 0 0 0 | 0 0 0 1 0 0 1 0',
 'set_pc_commit_o flush_if_o flush_ex_o flush_bp_o flush_tlb_o'),
 S('T2','Attente du cache instruction',T,
 '0 1 0 0 0 0 0 0 | 0 0 0 0 0 0 0 0 | 0 0 1 0 0 0 0 0 | 0 0 0 0 0 0 0 0',
 'flush_icache_o flush_dcache_o halt_frontend_o halt_o'),
 S('T3','Acquittement et nouvelle barrière ensemble',T,
 '0 1 1 0 0 0 0 0 | 0 1 1 0 0 1 0 0 | 0 0 0 0 0 0 0 0 | 1 0 0 0 0 0 0 0 | 0 0 0 0 0 0 0 0',
 'set_pc_commit_o flush_dcache_o halt_frontend_o halt_o'),
 S('T4','Purge et arrêt imbriqués',T,
 '0 1 0 1 1 0 0 0 | 0 0 0 0 0 0 0 1 | 1 0 1 1 0 0 0 0 | 0 0 0 1 0 1 1 0 | 0 0 0 0 0 0 0 0',
 'set_pc_commit_o flush_bp_o flush_tlb_o flush_dcache_o halt_o'),
 S('R1','Plusieurs producteurs du même registre',R,
 '5 0 5 255 0 5 8 5 1 5 4 5 5 | 5 0 0 255 0 5 8 5 1 5 4 5 5 | 5 0 2 255 0 5 8 5 1 5 4 5 5',
 'idx_o valid_o'),
 S('R2','Dépendance de x0 et de f0',R,
 '0 0 7 255 146 0 0 7 0 0 1 0 0 | 0 1 7 255 146 0 0 7 0 0 1 0 0 | 0 1 1 127 146 0 0 7 0 0 1 0 0',
 'valid_o idx_o'),
 S('R3','Masques d’émission et changement de banc',R,
 '6 0 6 237 76 6 2 6 6 6 6 6 6 | 6 1 6 237 76 6 2 6 6 6 6 6 6 | 6 1 2 105 76 6 2 6 6 6 6 6 6 | 6 1 4 178 76 6 2 6 6 6 6 6 6',
 'idx_o valid_o'),
 S('R4','Pointeur circulaire en présence de trous',R,
 '17 1 1 218 185 17 17 9 17 17 17 5 17 | 17 1 4 218 185 17 17 9 17 17 17 5 17 | 17 0 1 218 185 17 17 9 17 17 17 5 17 | 0 0 0 184 142 0 0 0 0 0 0 0 0 | 17 1 7 177 185 17 17 9 17 17 17 5 17',
 'valid_o idx_o'),
 S('L1','Contournement à vide et chargement spéculatif',L,
 '1 1 5 1 1 0 0 0 0 | 0 0 3 0 0 0 1 0 0 | 0 0 2 1 0 0 0 0 0',
 'ready_o lsu_ctrl_o.valid lsu_ctrl_o.trans_id lsu_ctrl_o.is_speculative_load'),
 S('L2','Mauvaise prédiction puis remplacement',L,
 '1 1 3 1 1 1 0 0 0 | 1 1 6 1 1 0 1 0 0 | 0 0 7 0 0 0 0 1 0 | 0 0 2 0 0 0 0 0 0',
 'ready_o lsu_ctrl_o.trans_id lsu_ctrl_o.is_speculative_load lsu_ctrl_o.is_speculative_load_miss'),
 S('L3','Deux retraits et purge',L,
 '1 1 4 0 0 0 0 0 0 | 1 1 6 0 0 0 0 0 0 | 0 0 7 0 0 0 1 1 0 | 1 1 3 1 1 1 0 0 1 | 0 0 2 0 0 0 0 0 0',
 'ready_o lsu_ctrl_o.valid lsu_ctrl_o.trans_id'),
 S('L4','Enchaînement sans bulle',L,
 '1 1 5 1 1 0 1 0 0 | 1 1 2 1 1 1 0 0 0 | 1 1 4 1 0 0 0 0 0 | 1 1 3 0 0 0 1 0 0 | 0 0 1 1 0 0 0 1 0 | 0 0 6 1 0 0 0 0 0',
 'ready_o lsu_ctrl_o.trans_id lsu_ctrl_o.is_speculative_load lsu_ctrl_o.is_speculative_load_miss'),
 S('M1','Résultat maintenu ou remplacé',M,
 'MUL 7 9 5 1 | ADD 6 11 2 1 | MUL -3 8 4 0',
 'mult_valid_o mult_trans_id_o $signed(result_o)'),
 S('M2','Produits hauts à signes différents',M,
 'MULH -5 -3 2 1 | MULHU -5 -3 3 1 | MULHSU -5 -3 4 1 | MULHSU 5 -3 5 1',
 'mult_valid_o $signed(result_o)'),
 S('M3','Produit tronqué à 32 bits',M,
 'MULW 1073741825 3 7 1 | MULW 2147483651 2 2 0 | MUL 2147483651 2 5 1 | ADD -13 -3 6 1',
 'mult_valid_o $signed(result_o)'),
 S('M4','Fenêtres du produit sans retenue',M,
 'CLMUL 27 13 3 1 | CLMULH -9223372036854775807 11 4 1 | CLMULR -9223372036854775807 11 0 1 | CLMULR 4611686018427387907 13 5 0',
 'mult_valid_o result_o'),
 S('I1','Chargement et valeur suivante',I,
 '1 0 0 41 | 0 0 0 0 | 0 0 1 0 | 1 0 1 17',
 'counter_val_o counter_val_upd_o'),
 S('I2','Écritures des deux moitiés',I,
 '1 0 0 19 | 1 1 1 37 | 0 0 1 0 | 1 0 1 11',
 'counter_val_o[35:32] counter_val_o[7:0] counter_val_upd_o[7:0]'),
 S('I3','Passage d’une retenue au mot haut',I,
 '0 1 0 30 | 1 0 0 4294967294 | 0 0 1 0 | 0 0 1 0 | 0 1 1 31',
 'counter_val_o[35:32] counter_val_o[7:0] counter_val_upd_o[35:32] counter_val_upd_o[7:0]'),
 S('I4','Débordement sur 36 bits et écritures simultanées',I,
 '1 0 1 4294967295 | 0 1 1 47 | 0 0 1 0 | 1 1 0 26 | 1 0 0 29 | 0 0 1 0',
 'counter_val_o[35:32] counter_val_o[7:0] counter_val_upd_o[35:32] counter_val_upd_o[7:0]')
]
