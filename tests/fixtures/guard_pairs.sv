module guard_pairs(input logic clk, a, b, input logic [3:0] d, output logic [3:0] q);
  always_ff @(posedge clk) begin
    if (a) q[2:1] <= d[1:0];
    if (!a) q[2:1] <= d[3:2];
    if (b) q[3:2] <= d[1:0];
    if (a && b) q[1:0] <= d[3:2];
  end
endmodule
