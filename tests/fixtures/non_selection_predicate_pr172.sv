package pr172_codes;
    typedef enum logic [11:0] {OFF = 12'h000, STALL = 12'h1a3, RUN = 12'hb73} mode_t;
endpackage

module non_selection_predicate_pr172 (
    input logic clk_i, select_i, enable,
    input logic [2:0] a, b,
    output logic logic_o, enum_o, sampled_o, alias_o
);
    import pr172_codes::*;
    mode_t mode_q;
    assign mode_q = select_i ? RUN : STALL;
    assign logic_o = ((a == b) && enable) || !(a != 3'd5);
    assign enum_o = (mode_q == RUN) || (mode_q == OFF);
    always_ff @(posedge clk_i) sampled_o <= (a != b) && enable;
    assign alias_o = (a == a) && enable;
endmodule

module non_selection_predicate_pr172_proof (
    input logic select_i, enable,
    input logic [2:0] a, b,
    output logic good, mutant
);
    wire logic_o, enum_o, sampled_o, alias_o;
    non_selection_predicate_pr172 dut(1'b0, select_i, enable, a, b, logic_o, enum_o, sampled_o, alias_o);
    assign good = logic_o == (((~|(a ^ b)) & enable) | (~|(a ^ 3'd5))) && enum_o == select_i;
    assign mutant = enum_o == 1'b0;
endmodule
