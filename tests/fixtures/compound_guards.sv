module compound_guards(input logic clk, a, b, c, d, output logic q, other);
  always_ff @(posedge clk) begin
    if ((a && !b) || c) q <= d;
  end
  always_ff @(posedge clk) other <= a;
endmodule
