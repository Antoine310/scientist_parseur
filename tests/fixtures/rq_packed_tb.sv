module rq_packed_tb;
  logic [6:0] x;
  logic k;
  int y;
  logic [1:0] row;
  rq_packed dut(.*);
  initial begin
    for (int i = 0; i < 256; i++) begin
      x = i[6:0];
      k = i[7];
      #1;
      $display("ROW %0d %0d %0d %0d", x, k, y, row);
    end
    $finish;
  end
endmodule
