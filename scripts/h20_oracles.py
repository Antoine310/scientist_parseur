"""Manual output tables in unsigned selector order, independent of the compiled alternatives."""
ID = "rtl/cv32e40p_id_stage.sv"
LSU = "rtl/cv32e40p_load_store_unit.sv"
TABLES = {
    # (file, first): (last, selector, target, width, input names, results by selector)
    (ID, 597): (607, "alu_op_a_mux_sel", "alu_operand_a", 32,
                "operand_a_fw_id pc_id_i imm_a operand_b_fw_id operand_c_fw_id", "abcdeaaa"),
    (ID, 609): (614, "imm_a_mux_sel", "imm_a", 32, "imm_z_type", "a0"),
    (ID, 704): (711, "alu_op_c_mux_sel", "operand_c", 32,
                "operand_c_fw_id operand_b_fw_id jump_target", "abca"),
    (ID, 748): (753, "bmask_a_mux", "bmask_a_id_imm", 5, "imm_s3_type", ["0", "a[4:0]"]),
    (ID, 754): (761, "bmask_b_mux", "bmask_b_id_imm", 5, "imm_s2_type imm_s3_type",
                ["a[4:0]", "b[4:0]", "0", "1"]),
    (ID, 763): (768, "alu_bmask_a_mux_sel", "bmask_a_id", 5, "operand_b_fw_id bmask_a_id_imm",
                ["a[9:5]", "b"]),
    (ID, 769): (774, "alu_bmask_b_mux_sel", "bmask_b_id", 5, "operand_b_fw_id bmask_b_id_imm",
                ["a[4:0]", "b"]),
    (ID, 784): (789, "mult_imm_mux", "mult_imm_id", 5, "imm_s3_type", ["0", "a[4:0]"]),
    (LSU, 172): (180, "wdata_offset", "data_wdata", 32, "data_wdata_ex_i",
                 ["a"] + [f"((a << {i}) | (a >> {32-i}))" for i in (8, 16, 24)]),
    (LSU, 222): (229, "rdata_offset_q", "rdata_w_ext", 32, "resp_rdata rdata_q",
                 ["a"] + [f"((a << {32-i}) | (b >> {i}))" for i in (8, 16, 24)]),
    (LSU, 291): (297, "data_type_q", "data_rdata_ext", 32,
                 "rdata_w_ext rdata_h_ext rdata_b_ext", "abcc"),
}
for start, letter, last in [(617, "a", 625), (683, "b", 691), (728, "c", 736)]:
    TABLES[ID, start] = (last, f"operand_{letter}_fw_mux_sel", f"operand_{letter}_fw_id", 32,
                         f"regfile_data_r{letter}_id regfile_alu_wdata_fw_i regfile_wdata_wb_i", "abca")

# A write may consume the previous value of a temporary after a conditional update.
# Manual result is a suffix from the last active row in outer ascending, inner descending order.
GRID = """module grid(input logic [1:0][2:0] enable, input logic [1:0][2:0] payload,
             input logic idle, output logic tmp, output logic y);
always_comb begin
  tmp = idle;
  for (int i=0; i<2; i++)
    for (int j=2; j>=0; j--)
      if (enable[i][j]) tmp = payload[i][j];
  y = ~tmp;
end
endmodule
"""
GRID_EXPECTED = """enable[1][0] ? payload[1][0] : enable[1][1] ? payload[1][1] :
enable[1][2] ? payload[1][2] : enable[0][0] ? payload[0][0] :
enable[0][1] ? payload[0][1] : enable[0][2] ? payload[0][2] : idle"""
