module store_bit #(parameter bit INV = 0)
  (input logic clk, en, d, output logic q);
  always_ff @(posedge clk)
    if (en) q <= d ^ INV;
endmodule

module channel(input logic clk, en, d, output logic q);
  store_bit #(.INV(1)) cell_i(.clk(clk), .en(en), .d(d), .q(q));
endmodule

module audit_top #(parameter bit EXTRA = 0)
  (input logic ca, cb, valid, data, output logic result);
  logic mid;
  channel a(.clk(ca), .en(valid), .d(data), .q(mid));
  channel b(.clk(cb), .en(valid), .d(mid), .q(result));
  if (EXTRA) begin : optional_lane
    logic unused;
    store_bit spare(.clk(ca), .en(valid), .d(data), .q(unused));
  end
  // store_bit phantom is only a comment.
endmodule
