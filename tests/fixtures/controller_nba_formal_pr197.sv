module controller_nba_formal_pr197_model #(parameter DROP_SAMPLE = 0) (
    input wire clk, rst_n,
    input wire [4:0] d,
    output reg [4:0] q
);
    always @(posedge clk or negedge rst_n)
        if (!rst_n) q <= 5'd0;
        else if (!DROP_SAMPLE) q <= d;
endmodule

module controller_nba_formal_pr197 #(parameter DROP_SAMPLE = 0)(
    input wire clk, rst_n, input wire [4:0] d
);
    wire [4:0] q;
    wire [4:0] last_sample;
    reg has_sample = 0;
    controller_nba_formal_pr197_model #(DROP_SAMPLE) dut(clk, rst_n, d, q);
    initial assume(!rst_n);
    always @(posedge clk or negedge rst_n)
        if (!rst_n) has_sample <= 1'b0;
        else has_sample <= 1'b1;
    for (genvar bit_index = 0; bit_index < 5; bit_index = bit_index + 1) begin: history
        reg acquired;
        always @(posedge clk) acquired <= d[bit_index];
        assign last_sample[bit_index] = has_sample && acquired;
    end
    always @(*) assert(q == last_sample);
    always @(posedge clk) if (rst_n && has_sample) cover(q != 0);
endmodule

module controller_nba_formal_pr197_mutant(input wire clk, rst_n, input wire [4:0] d);
    controller_nba_formal_pr197 #(1) check_model(clk, rst_n, d);
endmodule
