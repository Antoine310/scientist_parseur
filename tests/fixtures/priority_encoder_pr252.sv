module priority_encoder_pr252_probe #(
    parameter WIDTH = 8,
    parameter LSB_FIRST = 0,
    parameter REVERSE_ORACLE = 0
) (
    input wire [WIDTH-1:0] bits,
    output wire valid,
    output wire [$clog2(WIDTH)-1:0] index,
    output wire [WIDTH-1:0] one_hot
);
    priority_encoder #(.WIDTH(WIDTH), .LSB_HIGH_PRIORITY(LSB_FIRST)) dut (
        .input_unencoded(bits), .output_valid(valid),
        .output_encoded(index), .output_unencoded(one_hot)
    );
`ifdef FORMAL
    always @* begin
        assert(valid == (bits != 0));
        if (valid) begin
            assert(int'(index) < WIDTH);
            assert(bits[index]);
            assert(one_hot == ({{(WIDTH-1){1'b0}}, 1'b1} << index));
        end
    end
    for (genvar n = 0; n < WIDTH; n = n + 1) begin
        localparam EXPECT_LOW = LSB_FIRST ^ REVERSE_ORACLE;
        always @* if (bits[n] && valid) begin
            if (EXPECT_LOW) assert(int'(index) <= n);
            else assert(int'(index) >= n);
        end
    end
`endif
endmodule

module priority_encoder_pr252_formal(input wire [7:0] value);
    for (genvar mode = 0; mode < 2; mode = mode + 1) begin
        priority_encoder_pr252_probe #(2, mode) p2 (value[1:0], , , );
        priority_encoder_pr252_probe #(3, mode) p3 (value[2:0], , , );
        priority_encoder_pr252_probe #(5, mode) p5 (value[4:0], , , );
        priority_encoder_pr252_probe #(8, mode) p8 (value, , , );
    end
endmodule

module priority_encoder_pr252_negative(
    input wire [4:0] bits, output wire valid, output wire [2:0] index, output wire [4:0] one_hot
);
    priority_encoder_pr252_probe #(5, 1, 1) reversed (bits, valid, index, one_hot);
endmodule

`ifndef FORMAL
module priority_encoder_pr252_sim;
    parameter WIDTH = 8;
    parameter LSB_FIRST = 0;
    logic [WIDTH-1:0] bits;
    wire valid;
    wire [$clog2(WIDTH)-1:0] index;
    wire [WIDTH-1:0] one_hot;
    priority_encoder_pr252_probe #(WIDTH, LSB_FIRST) probe (bits, valid, index, one_hot);
    initial begin
        for (int n = 0; n < (1 << WIDTH); n = n + 1) begin
            bits = n;
            #1;
            $display("VECTOR %0d %0d %0d %0d", bits, valid, index, one_hot);
        end
        $finish;
    end
endmodule
`endif
