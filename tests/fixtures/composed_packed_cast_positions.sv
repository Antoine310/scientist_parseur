module composed_packed_cast_positions (
    input logic [6:3] a,
    input logic [0:3] b,
    input logic [2:0] idx,
    output logic signed [7:0] sign_wide,
    output logic [7:0] zero_wide,
    output logic [1:0] trimmed,
    output logic dynamic_bit
);
    assign sign_wide = $signed({a[5:4], b[2]});
    assign zero_wide = $unsigned({a[5:4], b[2]});
    assign trimmed = 2'({a[5:4], b[1:2]});
    assign dynamic_bit = a[idx];
endmodule
