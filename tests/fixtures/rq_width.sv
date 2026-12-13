module rq_width(input logic [3:0] x, output logic signed [5:0] sx,
                output logic [5:0] zx, output logic [1:0] low);
  assign sx = $signed(x);
  assign zx = $unsigned(x);
  assign low = x;
endmodule
