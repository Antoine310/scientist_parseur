package pr173_types;
    typedef enum logic [2:0] {IDLE = 3'd1, GO = 3'd5} mode_t;
    typedef struct packed {logic a; logic b;} pair_t;
endpackage

module non_selection_enum_transfer_pr173 (
    input logic clk_i, select_i,
    input pr173_types::pair_t pair_i,
    output pr173_types::mode_t copy_o, sampled_o, stable_o,
    output pr173_types::pair_t pair_o,
    output logic scalar_o
);
    import pr173_types::*;
    mode_t coded;
    enum logic {LO, HI} scalar_a, scalar_b;
    assign coded = select_i ? GO : IDLE;
    assign copy_o = coded;
    assign stable_o = GO;
    always_ff @(posedge clk_i) sampled_o <= coded;
    assign scalar_a = HI;
    assign scalar_b = scalar_a;
    assign scalar_o = scalar_b;
    assign pair_o = pair_i;
endmodule

module non_selection_enum_transfer_pr173_proof (
    input logic select_i,
    output logic good, mutant
);
    wire [2:0] copy_o, sampled_o, stable_o;
    wire [1:0] pair_o;
    wire scalar_o;
    non_selection_enum_transfer_pr173 dut(1'b0, select_i, 2'b00, copy_o, sampled_o, stable_o, pair_o, scalar_o);
    assign good = copy_o == (3'b001 | ({3{select_i}} & 3'b100)) && stable_o == 3'd5 && scalar_o;
    assign mutant = copy_o == 3'd1;
endmodule
