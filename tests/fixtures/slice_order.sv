module slice_order(input logic clk, a, b, input logic [3:0] x, y, output logic [9:4] q);
  always_ff @(posedge clk) begin
    if (a) q[9:6] <= x;
    if (b) q[7:4] <= y;
  end
endmodule
