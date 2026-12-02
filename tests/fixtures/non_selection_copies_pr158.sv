module non_selection_copies_pr158 (
    input logic clk,
    input logic enable,
    input logic signed [11:4] data,
    output logic signed [11:4] direct,
    output logic signed [11:4] sampled,
    output logic signed [15:0] resized
);
    assign direct = data;
    assign resized = data;
    always_ff @(posedge clk) begin
        if (enable) sampled <= data;
    end
endmodule
