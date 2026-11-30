package pr135_pkg;
  typedef enum logic [6:0] {OP_OTHER=7'd0, OP_ROR=7'd38} opcode_e;
endpackage
module signed_word_mux_pr135 (
  input pr135_pkg::opcode_e operator_i,
  input logic [31:0] shift_op_a,
  input logic shift_arithmetic,
  output logic [63:0] shift_op_a_32
);
  import pr135_pkg::*;
  assign shift_op_a_32 = (operator_i == OP_ROR) ?
    {shift_op_a, shift_op_a} :
    $signed({{32{shift_arithmetic & shift_op_a[31]}}, shift_op_a});
endmodule
