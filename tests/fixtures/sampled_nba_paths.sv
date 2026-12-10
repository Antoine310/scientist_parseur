module sampled_nba_paths(
    input logic clk_i, rst_ni, early, late, first_data, second_data,
    output logic q
);
    always_ff @(posedge clk_i or negedge rst_ni) begin
        if (!rst_ni) begin
            q <= 1'b0;
        end else begin
            if (early) q <= first_data;
            if (late) q <= second_data;
        end
    end
endmodule
