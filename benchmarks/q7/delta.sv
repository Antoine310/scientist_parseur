module bias(input logic [3:0] x, input logic down, output logic [3:0] y);
  always_comb begin
    if (down) y = x - 4'd3;
    else y = x + 4'd5;
  end
endmodule

module reorder(input logic [3:0] x, input logic reverse, output logic [3:0] y);
  always_comb begin
    if (reverse) y = {x[0],x[1],x[2],x[3]};
    else y = {x[2:0],x[3]};
  end
endmodule

module mask(input logic [3:0] x, input logic mode, output logic [3:0] y);
  always_comb begin
    if (mode) y = x & 4'h6;
    else y = x ^ 4'h9;
  end
endmodule

module delta(input logic [3:0] data, input logic sub, flip, clip,
             output logic [3:0] result);
  logic [3:0] u, v;
  bias a(.x(data), .down(sub), .y(u));
  reorder b(.x(u), .reverse(flip), .y(v));
  mask c(.x(v), .mode(clip), .y(result));
endmodule
