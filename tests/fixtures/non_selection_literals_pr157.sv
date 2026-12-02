module non_selection_literals_pr157 (
    input logic clk,
    input logic enable,
    output logic scalar,
    output logic [7:0] word,
    output logic [63:0] wide,
    output logic [1:0] sampled,
    output logic [7:0] resized
);
    assign scalar = 1'b1;
    assign wide = 64'd9223372036854775809;
    assign resized = 3'b101;
    always_comb begin
        if (enable) word = 8'b10000101;
        else word = 8'd34;
    end
    always_ff @(posedge clk) begin
        if (enable) sampled <= 2'b10;
    end
endmodule
