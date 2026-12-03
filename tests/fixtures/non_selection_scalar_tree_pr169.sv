module non_selection_scalar_tree_pr169 (
    input logic clk_i, select_i, a, b, c,
    input logic [1:0] packed_a_i, packed_b_i,
    output logic comb_o, repeat_o, sampled_o,
    output logic [1:0] packed_o
);
    assign comb_o = (a & ~b) | (select_i && c);
    always_comb repeat_o = (a ^ a) | (b ^ c);
    always_ff @(posedge clk_i) sampled_o <= !(a || b) ^ c;
    assign packed_o = (packed_a_i & ~packed_b_i) | packed_b_i;
endmodule

module non_selection_scalar_tree_pr169_proof(
    input logic select_i, a, b, c,
    output logic good, mutant
);
    wire comb_o, repeat_o, sampled_o;
    wire [1:0] packed_o;
    non_selection_scalar_tree_pr169 dut(1'b0, select_i, a, b, c, 2'b00, 2'b00, comb_o, repeat_o, sampled_o, packed_o);
    assign good = comb_o == (a && !b ? 1'b1 : select_i && c) && repeat_o == (b != c);
    assign mutant = comb_o == (select_i ? 1'b0 : a && !b);
endmodule
