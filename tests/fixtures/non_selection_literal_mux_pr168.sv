module non_selection_literal_mux_pr168 (
    input logic clk_i, select_i,
    input logic [3:0] word_i,
    output logic [3:0] true_literal_o, false_literal_o, both_literal_o, nba_o
);
    assign true_literal_o = select_i ? 4'd9 : word_i;
    assign false_literal_o = select_i ? word_i : 4'd6;
    assign both_literal_o = select_i ? 4'd3 : 4'd12;
    always_ff @(posedge clk_i) nba_o <= select_i ? word_i : 4'd0;
endmodule

module non_selection_literal_mux_pr168_proof(
    input logic select_i,
    input logic [3:0] word_i,
    output logic good, mutant
);
    wire [3:0] true_literal, false_literal, both_literal, unused_nba;
    non_selection_literal_mux_pr168 dut(1'b0, select_i, word_i, true_literal,
                                         false_literal, both_literal, unused_nba);
    wire [3:0] mask = {4{select_i}};
    assign good = true_literal == ((mask & 4'b1001) | (~mask & word_i)) &&
                  false_literal == ((mask & word_i) | (~mask & 4'b0110)) &&
                  both_literal == (mask ^ 4'b1100);
    assign mutant = both_literal == 4'b1100;
endmodule
