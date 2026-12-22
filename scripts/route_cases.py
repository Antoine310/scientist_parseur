"""Public inputs only. No intermediate names or answers."""
CASES = {
    "cv32e40p": {
        "operand": ("cv32e40p_core.ex_stage_i.alu_i.popcnt_i", "in_i", 3),
        "reset": ("cv32e40p_core.ex_stage_i.alu_i.alu_div_i", "Rst_RBI", 3),
        "decoder": ("cv32e40p_core.id_stage_i.decoder_i", "illegal_c_insn_i", 2),
    },
    "cva6-rv64": {
        "branch": ("cva6.ex_stage_i.branch_unit_i", "v_i", 2),
        "buffer": ("cva6.ex_stage_i.csr_buffer_i", "flush_i", 2),
        "floating": ("cva6.ex_stage_i.fpu_gen.fpu_i.fpu_gen.i_fpnew_bulk", "flush_i", 3),
    },
}
