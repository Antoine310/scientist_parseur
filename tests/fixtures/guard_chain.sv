module invert_stage(input logic x, output wire y);
  wire mid;
  assign mid = ~x;
  assign y = mid;
endmodule
module guarded_stage(input logic clk, enable, allow, override_i, d, alt, output logic q);
  always_ff @(posedge clk) begin
    if (enable) begin
      if (allow) q <= d;
    end
    if (override_i) q <= alt;
  end
endmodule
module guard_chain(input logic clk, enable, allow, override_i, source, alt, output wire result);
  wire link;
  invert_stage pre(.x(source), .y(link));
  guarded_stage post(.clk(clk), .enable(enable), .allow(allow), .override_i(override_i),
                     .d(link), .alt(alt), .q(result));
endmodule
