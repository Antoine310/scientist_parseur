module packed_complement(
    input logic [6:3] a,
    input logic [0:3] b,
    output logic [7:0] joined,
    output logic [6:3] arithmetic
);
    assign joined = {~a[5:4], ~(~a[5:4]), ~b[1:2], b[1:2]};
    assign arithmetic = -a;
endmodule
