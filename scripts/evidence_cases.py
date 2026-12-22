"""Public development questions. Manually transcribed RTL anchors, no snapshot IDs."""
CORE = "rtl/cv32e40p_core.sv"
ID = "rtl/cv32e40p_id_stage.sv"
IF = "rtl/cv32e40p_if_stage.sv"
EX = "rtl/cv32e40p_ex_stage.sv"
ALIGN = "rtl/cv32e40p_aligner.sv"
TOP = "core/cva6.sv"
COMMIT = "core/commit_stage.sv"
FRONT = "core/frontend/frontend.sv"

# Port witness = file, line, port, parent signal. Assignment witness =
# file, first line, last line, lhs, operator, optional (if line, arm).
PORTS = {
    "fs": (CORE, 980, "fs_off_o", "fs_off"),
    "fs_id": (CORE, 618, "fs_off_i", "fs_off"),
    "fs_dec": (ID, 1051, "fs_off_i", "fs_off_i"),
    "csr": (CORE, 978, "csr_rdata_o", "csr_rdata"),
    "csr_ex": (CORE, 840, "csr_rdata_i", "csr_rdata"),
    "fw": (CORE, 864, "regfile_alu_wdata_fw_o", "regfile_alu_wdata_fw"),
    "fw_id": (CORE, 715, "regfile_alu_wdata_fw_i", "regfile_alu_wdata_fw"),
    "fetch": (IF, 263, "fetch_rdata_i", "fetch_rdata"),
    "aligned": (IF, 264, "instr_aligned_o", "instr_aligned"),
    "pc": (IF, 270, "pc_o", "pc_if_o"),
    "pc_id": (CORE, 475, "pc_id_o", "pc_id"),
    "pc_in": (CORE, 562, "pc_id_i", "pc_id"),
    "pc_ex": (CORE, 578, "pc_ex_o", "pc_ex"),
    "ack": (TOP, 1168, "commit_ack_o", "commit_ack_commit_id"),
    "ack_issue": (TOP, 973, "commit_ack_i", "commit_ack_commit_id"),
    "ack_sb": ("core/issue_stage.sv", 221, "commit_ack_i", "commit_ack_i"),
    "halt": (TOP, 1410, "halt_o", "halt_ctrl"),
    "halt_fe": (TOP, 719, "halt_i", "halt_ctrl"),
    "halt_commit": (TOP, 1161, "halt_i", "halt_ctrl"),
    "instr": (TOP, 1166, "commit_instr_i", "commit_instr_id_commit"),
    "wdata": (TOP, 1177, "csr_wdata_o", "csr_wdata_commit_csr"),
    "commit_pc": (TOP, 1175, "pc_o", "pc_commit"),
    "commit_fe": (TOP, 722, "pc_commit_i", "pc_commit"),
    "commit_csr": (TOP, 1240, "pc_i", "pc_commit"),
}
WRITES = {
    "forward": (EX, 222, 222, "regfile_alu_wdata_fw_o", "=", (222, "yes")),
    "wide": (ALIGN, 111, 111, "instr_aligned_o", "=", (104, "yes")),
    "short": (ALIGN, 123, 123, "instr_aligned_o", "=", (104, "no")),
    "latch_id": (IF, 246, 246, "pc_id_o", "<=", (240, "yes")),
    "latch_ex": (ID, 1595, 1595, "pc_ex_o", "<=", (1594, "yes")),
    "flags": (COMMIT, 356, 359, "csr_wdata_o", "=", (355, "yes")),
    "single": (COMMIT, 360, 360, "csr_wdata_o", "=", (355, "no")),
    "pc0": (COMMIT, 118, 118, "pc_o", "=", None),
    "redirect": (FRONT, 406, 406, "npc_d", "=", (405, "yes")),
}

# Each sequence is required. Between consecutive ports a missing write means shared symbol.
CASES = {
    "cv32e40p": [
        ("F1", "cs_registers_i", "Comment fs_off atteint-il le décodeur ?", ["fs fs_id fs_dec"]),
        ("F2", "cs_registers_i", "Quelle garde autorise le forwarding CSR ?", ["csr csr_ex forward fw"]),
        ("F3", "cs_registers_i", "Comment cette donnée peut-elle revenir vers ID ?", ["csr csr_ex forward fw fw_id"]),
        ("F4", "if_stage_i.aligner_i", "Quels bras de longueur recopient fetch_rdata_i ?",
         ["fetch wide aligned", "fetch short aligned"]),
        ("F5", "if_stage_i.aligner_i", "Quel transfert conditionnel charge pc_id_o ?", ["pc latch_id pc_id"]),
        ("F6", "if_stage_i.aligner_i", "Quels deux transferts conditionnels relient pc_o à pc_ex_o ?",
         ["pc latch_id pc_id pc_in latch_ex pc_ex"]),
    ],
    "cva6-rv64": [
        ("V1", "commit_stage_i", "Quel fil porte l'acquittement jusqu'au scoreboard ?", ["ack ack_issue ack_sb"]),
        ("V2", "controller_i", "Quels ports reçoivent halt_ctrl en frontend et commit ?", ["halt halt_fe", "halt halt_commit"]),
        ("V3", "commit_stage_i", "Comment les deux bras du test de cumul écrivent-ils les flags ?",
         ["instr flags wdata", "instr single wdata"]),
        ("V4", "commit_stage_i", "Quel élément fournit le PC au bloc CSR ?", ["instr pc0 commit_pc commit_csr"]),
        ("V5", "commit_stage_i", "Comment le PC atteint-il le frontend ?", ["instr pc0 commit_pc commit_fe"]),
        ("V6", "controller_i", "Comment halt_i intervient-il dans le calcul de npc_d en redirection ?",
         ["halt halt_fe redirect"]),
    ],
}
