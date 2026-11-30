module procedural_bit_copy_pr138 (
  input logic [31:0] instr_rdata_i,
  input logic enable_i, override_i,
  input logic [2:0] mode_i,
  output logic fpu_op_mod, scalar_replication_c_o
);
  always_comb begin
    fpu_op_mod = 1'b0;
    scalar_replication_c_o = 1'b0;
    if (enable_i) begin
      case (mode_i) inside
        3'd0: scalar_replication_c_o = instr_rdata_i[14];
        3'd1: scalar_replication_c_o = instr_rdata_i[14];
        3'd2: fpu_op_mod = instr_rdata_i[14];
        3'd3: fpu_op_mod = instr_rdata_i[14];
        default: ;
      endcase
    end
    if (override_i) fpu_op_mod = 1'b1;
  end
endmodule
