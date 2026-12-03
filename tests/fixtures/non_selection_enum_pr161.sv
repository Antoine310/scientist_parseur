package pr161_codes;
    typedef enum logic [2:0] {P_IDLE = 3'd2, P_GO = 3'd5} command_t;
endpackage

module non_selection_enum_pr161 (
    input logic clk,
    input logic enable,
    output pr161_codes::command_t command_o,
    output logic [1:0] sampled_o,
    output logic [8:0] wide_o
);
    import pr161_codes::*;
    enum logic [1:0] {L_IDLE, L_RUN, L_DONE} sampled;
    enum logic [8:0] {W_IDLE, W_RUN} wide;
    assign command_o = P_GO;
    assign sampled_o = sampled;
    assign wide_o = wide;
    assign wide = W_RUN;
    always_ff @(posedge clk) begin
        if (enable) sampled <= L_DONE;
        else sampled <= sampled;
    end
endmodule
