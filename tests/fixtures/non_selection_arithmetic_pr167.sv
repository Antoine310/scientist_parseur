module non_selection_arithmetic_pr167 (
  input logic select_i, clk_i,
  input logic [3:0] a_i, b_i,
  output logic [3:0] sum_o, inc_o, dec_o, rev_o, sampled_o
);
  assign sum_o = a_i + b_i;
  assign inc_o = a_i + 4'b0001;
  assign dec_o = a_i - 4'b0001;
  assign rev_o = 4'b1111 - a_i;
  always_ff @(posedge clk_i) sampled_o <= a_i + b_i;
endmodule

module non_selection_arithmetic_pr167_proof (
  input logic select_i,
  input logic [3:0] a_i, b_i,
  output logic good, mutant
);
  logic [3:0] sum_o, inc_o, dec_o, rev_o, sampled_o;
  non_selection_arithmetic_pr167 dut (.clk_i(1'b0), .*);
  function automatic [3:0] ripple(input logic [3:0] a, b, input logic sub);
    logic carry, bit_b;
    carry = sub;
    for (int i=0; i<4; i++) begin
      bit_b = b[i] ^ sub;
      ripple[i] = a[i] ^ bit_b ^ carry;
      carry = (a[i] & bit_b) | (a[i] & carry) | (bit_b & carry);
    end
  endfunction
  assign good = (sum_o == ripple(a_i,b_i,1'b0))
             && (inc_o == ripple(a_i,4'b0001,1'b0))
             && (dec_o == ripple(a_i,4'b0001,1'b1))
             && (rev_o == ripple(4'b1111,a_i,1'b1));
  assign mutant = good && (!select_i || (sum_o == (ripple(a_i,b_i,1'b0) ^ 4'b0001)));
endmodule
