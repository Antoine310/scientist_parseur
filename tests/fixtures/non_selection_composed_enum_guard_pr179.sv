package pr179_codes;
    typedef enum logic [3:0] {IDLE = 4'd1, GO = 4'd5, STOP = 4'd6, DBG = 4'd13} mode_t;
endpackage

module non_selection_composed_enum_guard_pr179 (
    input logic clk_i, select_i, b, busy,
    output pr179_codes::mode_t short_o, long_o, nba_o
);
    import pr179_codes::*;
    assign short_o = (select_i || b) ? GO : STOP;
    assign long_o = ((select_i | b) && !busy) ? DBG : IDLE;
    always_ff @(posedge clk_i) nba_o <= (select_i || b) ? GO : STOP;
endmodule

module non_selection_composed_enum_guard_pr179_proof (
    input logic select_i, b, busy,
    output logic good, mutant
);
    wire [3:0] short_o, long_o, nba_o;
    non_selection_composed_enum_guard_pr179 dut(1'b0, select_i, b, busy, short_o, long_o, nba_o);
    wire guard_i = ~(~select_i & ~b);
    assign good = short_o == (4'd6 ^ ({4{guard_i}} & 4'd3))
                  && long_o == (4'd1 | ({4{guard_i & ~busy}} & 4'd12));
    assign mutant = short_o == (select_i ? 4'd6 : (b ? 4'd5 : 4'd6));
endmodule
