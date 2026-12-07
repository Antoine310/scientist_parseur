package pr170_codes;
    typedef enum logic [1:0] {OFF = 2'd1, ON = 2'd3} mode_t;
    localparam logic [3:0] CHECK = 4'd9;
endpackage

module non_selection_equality_pr170(
    input logic clk_i, select_i,
    input logic [3:0] a, b,
    output logic equal_o, mismatch_o, enum_o, package_o, sampled_o, alias_o
);
    import pr170_codes::*;
    mode_t mode_q;
    assign mode_q = select_i ? ON : OFF;
    assign equal_o = a == b;
    assign mismatch_o = a != 4'd6;
    assign enum_o = mode_q == ON;
    assign package_o = a == CHECK;
    always_ff @(posedge clk_i) sampled_o <= a == b;
    assign alias_o = a == a;
endmodule

module non_selection_equality_pr170_proof(
    input logic select_i,
    input logic [3:0] a, b,
    output logic good, mutant
);
    wire equal_o, mismatch_o, enum_o, package_o, sampled_o, alias_o;
    non_selection_equality_pr170 dut(1'b0, select_i, a, b, equal_o, mismatch_o, enum_o, package_o, sampled_o, alias_o);
    assign good = equal_o == (~|(a ^ b)) && mismatch_o == (|(a ^ 4'd6)) &&
                  enum_o == select_i && package_o == (~|(a ^ 4'd9));
    assign mutant = enum_o == 1'b0;
endmodule
