module capture(input logic clk, clear, take, input logic [3:0] x, output logic [3:0] y);
  always_ff @(posedge clk) begin
    if (take) y <= x;
    if (clear) y <= 4'd0;
  end
endmodule

module transform(input logic [3:0] x, input logic invert, output logic [3:0] y);
  always_comb begin
    if (invert) y = ~x;
    else y = x + 4'd1;
  end
endmodule

module publish(input logic clk, send, input logic [3:0] x, output logic [3:0] y);
  always_ff @(posedge clk) begin
    if (send) y <= x;
  end
endmodule

module relay(input logic clk, wipe, load, neg, fire, input logic [3:0] data,
             output logic [3:0] result);
  logic [3:0] u, v;
  capture a(.clk(clk), .clear(wipe), .take(load), .x(data), .y(u));
  transform b(.x(u), .invert(neg), .y(v));
  publish c(.clk(clk), .send(fire), .x(v), .y(result));
endmodule
