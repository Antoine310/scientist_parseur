module non_selection_binary_gate_pr165 (
  input logic select_i, flag_i,
  input logic [3:0] a_i, b_i,
  input logic clk_i,
  output logic and_o, or_o, sampled_o,
  output logic [3:0] band_o, bor_o, bxor_o, composed_o
);
  assign and_o = select_i && flag_i;
  assign or_o = select_i || flag_i;
  assign band_o = a_i & b_i;
  assign bor_o = a_i | b_i;
  assign bxor_o = a_i ^ b_i;
  assign composed_o = a_i & ~b_i;
  always_ff @(posedge clk_i) sampled_o <= select_i & flag_i;
endmodule

module non_selection_binary_gate_pr165_proof (
  input logic select_i, flag_i,
  input logic [3:0] a_i, b_i,
  output logic good, mutant
);
  logic and_o, or_o, sampled_o;
  logic [3:0] band_o, bor_o, bxor_o, composed_o;
  non_selection_binary_gate_pr165 dut (.clk_i(1'b0), .*);
  wire [3:0] and_ref, or_ref, xor_ref;
  for (genvar i = 0; i < 4; i++) begin : gen_ref
    assign and_ref[i] = a_i[i] ? b_i[i] : 1'b0;
    assign or_ref[i] = a_i[i] ? 1'b1 : b_i[i];
    assign xor_ref[i] = a_i[i] != b_i[i];
  end
  assign good = (and_o == (select_i ? flag_i : 1'b0))
             && (or_o == (select_i ? 1'b1 : flag_i))
             && (band_o == and_ref) && (bor_o == or_ref) && (bxor_o == xor_ref);
  assign mutant = good && (!select_i || (and_o == !flag_i));
endmodule
