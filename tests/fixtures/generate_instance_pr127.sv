module generate_instance_leaf_pr127(
    input logic clk, d,
    output logic q
);
    logic [1:0] bits;
    logic bit_copy;
    assign bits = {d,d};
    assign bit_copy = bits[0];
    always_ff @(posedge clk) q <= d;
endmodule

module generate_instance_pr127(
    input logic clk_a, clk_b, a, b,
    output logic qa, qb
);
    if (1) begin : g1
        logic src;
        assign src = a;
        generate_instance_leaf_pr127 u_reg(.clk(clk_a), .d(src), .q(qa));
    end
    if (1) begin : g2
        if (1) begin : inner
            logic src;
            assign src = b;
            generate_instance_leaf_pr127 u_reg(.clk(clk_b), .d(src), .q(qb));
        end
    end
    if (0) begin : inactive
        logic unused;
        generate_instance_leaf_pr127 u_reg(.clk(clk_a), .d(b), .q(unused));
    end
endmodule
