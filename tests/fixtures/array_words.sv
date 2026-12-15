module word_lane #(parameter int W = 2)(input logic [W-1:0] d, output wire [W-1:0] q);
  assign q = d;
endmodule
module array_words #(parameter int W = `WORD_WIDTH)(
    input logic [3*W-1:0] data, output wire [3*W-1:0] a, b);
  word_lane #(.W(W)) down[5:3](.d(data), .q(a));
  word_lane #(.W(W)) up[2:4](.d(data), .q(b));
endmodule
