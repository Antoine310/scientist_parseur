"""Physical source transcriptions on the two development CPUs."""
ALU = "rtl/cv32e40p_alu.sv"
EX = "rtl/cv32e40p_ex_stage.sv"
TOP = "rtl/cv32e40p_core.sv"
RV = "core/cva6.sv"
EXEC = "core/ex_stage.sv"
ANSWERS = {
    "operand": [["operand_a_i", ALU, 745], ["alu_operand_a_i", EX, 268],
                ["alu_operand_a_ex", TOP, 761]],
    "reset": [["rst_n", ALU, 900], ["rst_n", EX, 265], ["rst_ni", TOP, 756]],
    "decoder": [["illegal_c_insn_i", "rtl/cv32e40p_id_stage.sv", 1023],
                ["illegal_c_insn_id", TOP, 565]],
    "branch": [["v_i", EXEC, 365], ["v", RV, 1108]],
    "buffer": [["flush_i", EXEC, 388], ["flush_ctrl_ex", RV, 1008]],
    "floating": [["flush_i", "core/fpu_wrap.sv", 551], ["flush_i", EXEC, 476],
                 ["flush_ctrl_ex", RV, 1008]],
}
