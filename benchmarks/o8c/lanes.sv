module lane #(parameter logic signed [3:0] MASK = -4'sd2)
  (input logic clk, en, clear, input logic [3:0] data, output logic [3:0] q);
  always_ff @(negedge clk) begin
    if (en) q <= data ^ MASK;
    if (clear) q <= data & MASK;
  end
endmodule

module lanes(input logic clk, en, clear, input logic [3:0] data,
             output logic [3:0] lo, hi);
  lane a(.clk(clk), .en(en), .clear(clear), .data(data), .q(lo));
  lane #(.MASK(4'sd3)) b(.clk(clk), .en(en), .clear(clear), .data(data), .q(hi));
endmodule
