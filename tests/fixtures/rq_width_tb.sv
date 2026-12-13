module rq_width_tb;
  logic [3:0] x;
  logic signed [5:0] sx;
  logic [5:0] zx;
  logic [1:0] low;
  rq_width dut(.*);
  initial begin
    for (int i = 0; i < 16; i++) begin
      x = i[3:0];
      #1;
      $display("WORD %0d %0d %0d %0d", x, $unsigned(sx), zx, low);
    end
    $finish;
  end
endmodule
