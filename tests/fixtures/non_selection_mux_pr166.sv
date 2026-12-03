module non_selection_mux_pr166 (
  input logic select_i, x_i, y_i,
  input logic [3:0] a_i, b_i,
  input logic clk_i,
  output logic scalar_o, sampled_o,
  output logic [3:0] mux_o, composed_o
);
  assign scalar_o = select_i ? x_i : y_i;
  assign mux_o = select_i ? a_i : b_i;
  assign composed_o = !select_i ? a_i : b_i;
  always_ff @(posedge clk_i) sampled_o <= select_i ? x_i : y_i;
endmodule

module non_selection_mux_pr166_proof (
  input logic select_i, x_i, y_i,
  input logic [3:0] a_i, b_i,
  output logic good, mutant
);
  logic scalar_o, sampled_o;
  logic [3:0] mux_o, composed_o;
  non_selection_mux_pr166 dut (.clk_i(1'b0), .*);
  wire scalar_ref = (select_i & x_i) | (~select_i & y_i);
  wire [3:0] mux_ref = ({4{select_i}} & a_i) | ({4{~select_i}} & b_i);
  assign good = (scalar_o == scalar_ref) && (mux_o == mux_ref);
  assign mutant = good && (!select_i || (mux_o == b_i));
endmodule
