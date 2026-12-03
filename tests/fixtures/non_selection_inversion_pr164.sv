module non_selection_inversion_pr164 (
  input logic select_i,
  input logic [3:0] word_i, other_i,
  output logic logical_o, scalar_o,
  output logic [3:0] vector_o, composed_o
);
  always_comb begin
    logical_o = !select_i;
    scalar_o = ~select_i;
  end
  assign vector_o = ~word_i;
  assign composed_o = ~(word_i | other_i);
endmodule

module non_selection_inversion_pr164_proof (
  input logic select_i,
  input logic [3:0] word_i, other_i,
  output logic good, mutant
);
  logic logical_o, scalar_o;
  logic [3:0] vector_o, composed_o;
  non_selection_inversion_pr164 dut (.*);
  assign good = (logical_o == (1'b1 - select_i))
             && (scalar_o == (1'b1 - select_i))
             && (vector_o == (4'd15 - word_i));
  assign mutant = good && (!select_i || (logical_o == select_i));
endmodule
