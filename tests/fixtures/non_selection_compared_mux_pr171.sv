package pr171_codes;
    typedef enum logic [1:0] {OFF = 2'd1, ON = 2'd3} mode_t;
    localparam logic [3:0] PICK_ON = 4'd9;
    localparam logic [3:0] PICK_OFF = 4'd5;
endpackage

module non_selection_compared_mux_pr171(
    input logic clk_i, select_i,
    input logic [1:0] a, b,
    input logic [3:0] x, y,
    output logic [3:0] signal_o, literal_o, package_o, nba_o
);
    import pr171_codes::*;
    mode_t state_q;
    assign state_q = select_i ? ON : OFF;
    assign signal_o = (a == b) ? x : y;
    assign literal_o = (a != 2'd2) ? 4'd3 : x;
    assign package_o = (state_q == ON) ? PICK_ON : PICK_OFF;
    always_ff @(posedge clk_i) nba_o <= (a == b) ? x : 4'd0;
endmodule

module non_selection_compared_mux_pr171_proof(
    input logic select_i,
    input logic [1:0] a, b,
    input logic [3:0] x, y,
    output logic good, mutant
);
    wire [3:0] signal_o, literal_o, package_o, nba_o;
    non_selection_compared_mux_pr171 dut(1'b0, select_i, a, b, x, y, signal_o, literal_o, package_o, nba_o);
    wire [3:0] eq_mask = {4{~|(a ^ b)}};
    wire [3:0] ne_mask = {4{|(a ^ 2'd2)}};
    assign good = signal_o == ((eq_mask & x) | (~eq_mask & y)) &&
                  literal_o == ((ne_mask & 4'd3) | (~ne_mask & x)) &&
                  package_o == (({4{select_i}} & 4'd9) | ({4{~select_i}} & 4'd5));
    assign mutant = package_o == 4'd5;
endmodule
