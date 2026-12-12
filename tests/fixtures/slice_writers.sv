module slice_writers(input logic clk, a, b, c, input logic [3:0] x, y, z,
                     input logic [2:0] selector, output logic [9:2] q, output logic [7:0] dyn);
  always @(posedge clk) begin
    if (a) q[9:6] <= x;
    if (b) q[7:4] <= y;
  end
  always @(posedge clk) if (c) q[5:2] <= z;
  always_ff @(posedge clk) begin
    dyn[selector] <= a;
    dyn[0] <= b;
  end
endmodule
