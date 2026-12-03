package pr175_codes;
    typedef enum logic [2:0] {IDLE = 3'd1, GO = 3'd5, STOP = 3'd6} mode_t;
endpackage

module non_selection_enum_mux_pr175 (
    input logic clk_i, select_i, alternate_i,
    output pr175_codes::mode_t constant_o, mixed_o, sampled_o
);
    import pr175_codes::*;
    mode_t coded;
    assign coded = alternate_i ? STOP : GO;
    assign constant_o = select_i ? GO : IDLE;
    assign mixed_o = select_i ? IDLE : coded;
    always_ff @(posedge clk_i) sampled_o <= select_i ? GO : IDLE;
endmodule

module non_selection_enum_mux_pr175_proof (
    input logic select_i, alternate_i,
    output logic good, mutant
);
    wire [2:0] constant_o, mixed_o, sampled_o;
    non_selection_enum_mux_pr175 dut(1'b0, select_i, alternate_i, constant_o, mixed_o, sampled_o);
    wire [2:0] code = 3'b100 | {1'b0, alternate_i, ~alternate_i};
    assign good = constant_o == (3'b001 | ({3{select_i}} & 3'b100))
                  && mixed_o == (({3{select_i}} & 3'b001) | ({3{~select_i}} & code));
    assign mutant = constant_o == 3'd1;
endmodule
