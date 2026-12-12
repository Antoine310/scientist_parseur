module array_lane(input logic d, output wire q);
  assign q = d;
endmodule
module array_bounds(input logic [2:0] data, output wire [2:0] a, b);
  array_lane down[5:3](.d(data), .q(a));
  array_lane up[2:4](.d(data), .q(b));
endmodule
