package pr133_pkg;
  typedef enum logic [6:0] {
    OP_ABS=7'd20, OP_ADDR=7'd28, OP_SUBR=7'd29,
    OP_ADDUR=7'd30, OP_SUBUR=7'd31, OP_BINS=7'd42
  } opcode_e;
  typedef enum logic [2:0] {MUL_OTHER=3'd0, MUL_IR=3'd3} mul_e;
endpackage
module enum_word_mux_pr133 (
  input pr133_pkg::opcode_e opcode_i,
  input pr133_pkg::mul_e mul_i,
  input logic subrot_i, sign_i,
  input logic [31:0] a_i,b_i,neg_i,c_i,mask_i,short_i,
  output logic [31:0] adder_o,round_o,bins_o,short_o
);
  import pr133_pkg::*;
  assign adder_o = (opcode_i == OP_ABS) ? neg_i :
                    (subrot_i ? {b_i[15:0],a_i[31:16]} : a_i);
  assign round_o = ((opcode_i == OP_ADDR) || (opcode_i == OP_SUBR) ||
                    (opcode_i == OP_ADDUR) || (opcode_i == OP_SUBUR)) ?
                    {1'b0,mask_i[31:1]} : '0;
  assign bins_o = (opcode_i == OP_BINS) ? c_i : {32{sign_i}};
  assign short_o = (mul_i == MUL_IR) ? {1'b0,short_i[31:1]} : '0;
endmodule
