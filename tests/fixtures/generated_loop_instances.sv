module generated_loop_leaf #(parameter int DELTA = 0)(
    input  logic [3:0] data_i,
    output logic [3:0] data_o
);
    assign data_o = data_i ^ 4'(DELTA);
endmodule

module generated_loop_instances(
    input  logic [2:0][3:0] data_i,
    output wire  [2:0][3:0] data_o
);
    for (genvar slot = 4; slot >= -2; slot -= 3) begin : lane
        localparam int OUTPUT_INDEX = (slot + 2) / 3;
        wire [3:0] mapped;
        if (slot != 1) begin : direct
            generated_loop_leaf #(.DELTA(slot)) leaf (
                .data_i(data_i[OUTPUT_INDEX]),
                .data_o(mapped)
            );
        end else begin : alternate
            generated_loop_leaf #(.DELTA(7)) leaf (
                .data_i(data_i[OUTPUT_INDEX]),
                .data_o(mapped)
            );
        end
        assign data_o[OUTPUT_INDEX] = mapped;
    end
endmodule
