module non_selection_fill_pr160 (
    input logic clk,
    input logic enable,
    output logic clear,
    output logic [63:0] wide,
    output logic [11:0] sampled,
    output logic [3:0] unknown_o
);
    assign clear = '0;
    assign wide = '1;
    assign unknown_o = 'x;
    always_ff @(posedge clk) begin
        if (enable) sampled <= '1;
        else sampled <= '0;
    end
endmodule
