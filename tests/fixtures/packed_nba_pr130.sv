module packed_nba_pr130 (
  input logic clk, rst_n,
  input logic [1:0] en_a, en_b,
  input logic [31:0] a, b,
  output logic [1:0][31:0] mem
);
  always_ff @(posedge clk or negedge rst_n) begin
    if (~rst_n) mem[0] <= 32'd0;
    else mem[0] <= 32'd0;
  end
  genvar i;
  for (i=1; i<2; i++) begin : gen_word
    always_ff @(posedge clk or negedge rst_n) begin
      if (rst_n == 1'b0) mem[i] <= 32'd0;
      else begin
        if (en_a[i] == 1'b1) mem[i] <= a;
        if (en_b[i] == 1'b1) mem[i] <= b;
      end
    end
  end
endmodule
