package pr129_pkg;
  typedef enum logic [6:0] {OP_ZERO=7'd0, OP_ONE=7'd1, OP_HIGH=7'd64, OP_ALL=7'd127} opcode_e;
  typedef enum logic [1:0] {PR_ZERO=2'd0, PR_ONE=2'd1, PR_TWO=2'd2, PR_THREE=2'd3} priv_e;
endpackage
module selection_composition_pr129 (
  input logic gate_i,
  input logic [31:0] data_i,
  input logic [4:0] selector_i,
  input logic [31:0][4:0] words_i,
  input pr129_pkg::opcode_e opcode_i,
  input pr129_pkg::priv_e priv_i,
  output logic gate_l_o, gate_r_o, opcode_o, priv_o,
  output logic [4:0] word_low_o, word_high_o
);
  assign gate_l_o = gate_i & data_i[selector_i];
  assign gate_r_o = data_i[selector_i] & gate_i;
  assign opcode_o = opcode_i[0];
  assign priv_o = priv_i[0];
  assign word_low_o = words_i[0];
  assign word_high_o = words_i[31];
endmodule
