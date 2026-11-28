module flow_identity_pr126(
    input logic clk, other_clk, outer_src, inner_src, outer_en, inner_en, data_i,
    output logic q_outer, q_inner, q_scoped,
    output logic [1:0] bit_q,
    output logic [3:0] range_q
);
    logic src, en, tick;
    assign src = outer_src;
    assign en = outer_en;
    assign tick = other_clk;
    always_ff @(posedge tick)
        if (en) q_outer <= src;

    if (1) begin : g
        logic src, en, tick, q;
        assign src = inner_src;
        assign en = inner_en;
        assign tick = clk;
        always_ff @(posedge tick)
            if (en) begin
                q_inner <= src;
                q <= src;
            end
        assign q_scoped = q;
    end
    always_ff @(posedge clk) bit_q[0] <= data_i;
    always_ff @(posedge clk) range_q[2:1] <= {inner_src, outer_src};
endmodule
